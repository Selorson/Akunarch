//! Đợt 2 · Phần C — Trạm Mây Colab ngay trong Akunarch (`CLOUD_UI_PLAN.md` Mục 1, 2, 4).
//! - Anh tick việc TRELLIS.2 / tệp `.glb` cần nén → bảng xác nhận + ước tính CU → bấm đẩy.
//! - Chế độ SSH: tự gọi cầu nối chung `colab_ssh_bridge.py` (khóa `session.lock` dùng chung với FilmForge),
//!   đọc sự kiện `SELORSON_EVENT=`, nạp `conn.txt` vào RAM rồi xóa tệp ngay.
//! - Token chỉ nằm trong RAM (`CloudLaneState`), không ghi `akunarch.db`, log, sự kiện hay giao diện.

use crate::gpu_queue::{
    archive_stale_master_glb, attach_remote_bearer, glb_uses_ktx2_basisu,
    is_remote_comfy_job, kill_process_tree, parse_remote_comfy_url, redact_comfy_secrets,
    resolve_remote_comfy_endpoint, shutdown_remote_comfy_endpoint, split_comfy_connection_input,
    validate_remote_comfy_token, ComfyCloudConfig, GpuJobQueue, ResolvedRemoteEndpoint,
    SELORSON_USER_AGENT,
};
use chrono::Utc;
use serde::Serialize;
use serde_json::Value;
use std::path::{Path, PathBuf};
use std::process::Stdio;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tokio::io::AsyncBufReadExt;
use tokio::sync::Notify;

pub const OWNER_AKUNARCH: &str = "akunarch";
pub const DEFAULT_SESSION_NAME: &str = "selorson";
pub const DEFAULT_SSH_LOCAL_PORT: u16 = 18188;
/// Hạn tự tắt của cầu dao trên mây; "Giữ máy chờ duyệt" phải nhỏ hơn số này.
pub const CLOUD_WATCHDOG_IDLE_MIN: u32 = 15;
pub const USAGE_POLL_MIN_INTERVAL: Duration = Duration::from_secs(60);
/// Cloudflare cắt mỗi yêu cầu ở ~100 MB nên đường dán tay `trycloudflare` không gửi được tệp lớn hơn.
pub const MAX_TRYCLOUDFLARE_UPLOAD_BYTES: u64 = 95 * 1024 * 1024;
/// Trùng trần `DEFAULT_MAX_KTX2_UPLOAD_BYTES` của `colab_worker.py`.
pub const MAX_KTX2_UPLOAD_BYTES: u64 = 512 * 1024 * 1024;

// --- Số đo thật trên Colab Pro+ (nguồn: COLAB_LEDGER.md, Bảng số đo Phần 0, 2026-12-01) ---
pub const L4_RATE_CU_PER_HOUR: f64 = 2.33;
/// Nạp gói `trellis2` (14,16 GiB) vào NVMe trên L4.
pub const L4_LOAD_TRELLIS_MIN: f64 = 1.05;
/// Đúc nóng 1 mảnh TRELLIS.2 (120k mặt, tex 2K) trên L4.
pub const L4_RUN_TRELLIS_MIN_PER_PART: f64 = 2.49;
// --- Số đo thật trên G4 (nguồn: docs/redo/trellis_batch_plan.md, lượt đúc 17 mảnh job #364–#380, 2026-12-03) ---
/// Colab tính G4 ở 12,35 CU/giờ (bảng cũ 5,36 là sai).
pub const G4_RATE_CU_PER_HOUR: f64 = 12.35;
/// Đúc nóng 1 mảnh TRELLIS.2 trên G4: ~50 giây (nhanh ~3 lần L4, chưa tính tải `.glb` về máy).
pub const G4_RUN_TRELLIS_MIN_PER_PART: f64 = 50.0 / 60.0;
/// Số đo lượt thật 21 tệp (📦 Drive Inbox, T4 High-RAM, 2026-12-10→11): ~33 giờ, trung bình ~90 phút/tệp (19–158 phút, UASTC L4 + BC7 chạy CPU).
/// shortcut: số đo T4, các card khác chưa đo (nén chạy CPU nên chỉ lệch theo số nhân); đo lại khi chạy KTX2 trên L4/G4.
pub const KTX2_RUN_MIN_PER_FILE: f64 = 90.0;
pub const KTX2_TOOLS_SETUP_MIN_GUESS: f64 = 1.0;

pub const EXIT_NO_GPU: i32 = 3;
pub const EXIT_LOCKED_BY_OTHER: i32 = 4;
pub const EXIT_DRIVE_CONSENT_TIMEOUT: i32 = 5;

pub const ALLOWED_CLOUD_GPUS: &[&str] = &["L4", "G4", "A100", "H100"];

pub fn gpu_rate_cu_per_hour(gpu: &str) -> f64 {
    match gpu.trim().to_ascii_uppercase().as_str() {
        "T4" => 1.17,
        "G4" => G4_RATE_CU_PER_HOUR,
        "A100" => 6.89,
        "H100" => 11.77,
        _ => L4_RATE_CU_PER_HOUR,
    }
}

fn round2(v: f64) -> f64 {
    (v * 100.0).round() / 100.0
}

fn now_unix() -> f64 {
    Utc::now().timestamp_millis() as f64 / 1000.0
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct CloudEstimate {
    pub bundle_mode: String,
    pub bundle_label: String,
    pub trellis_parts: usize,
    pub ktx2_files: usize,
    pub gpu: String,
    pub rate_cu_h: f64,
    pub load_min: f64,
    pub run_min: f64,
    pub total_min: f64,
    pub cu: f64,
    pub measured: bool,
    pub note: String,
}

/// Ước tính phút + CU cho 1 lượt đẩy (thời gian theo số đo L4, đơn giá theo card đầu tiên anh cho phép).
pub fn estimate_cloud_cost(trellis_parts: usize, ktx2_files: usize, gpu: &str, warm: bool) -> CloudEstimate {
    let (bundle_mode, bundle_label) = if trellis_parts > 0 {
        ("trellis2", "Đúc 3D TRELLIS.2 (14,16 GiB)")
    } else {
        ("ktx2_batch", "Nén KTX2 (không nạp model)")
    };
    let mut load_min = 0.0;
    if !warm {
        if trellis_parts > 0 {
            load_min += L4_LOAD_TRELLIS_MIN;
        }
        if ktx2_files > 0 {
            load_min += KTX2_TOOLS_SETUP_MIN_GUESS;
        }
    }
    let gpu_u = gpu.trim().to_ascii_uppercase();
    let gpu_u = if gpu_u.is_empty() { "L4".to_string() } else { gpu_u };
    let is_l4 = gpu_u == "L4";
    let is_g4 = gpu_u == "G4";
    let trellis_min_per_part = if is_g4 { G4_RUN_TRELLIS_MIN_PER_PART } else { L4_RUN_TRELLIS_MIN_PER_PART };
    let run_min = trellis_min_per_part * trellis_parts as f64 + KTX2_RUN_MIN_PER_FILE * ktx2_files as f64;
    let total_min = round2(load_min + run_min);
    let rate = gpu_rate_cu_per_hour(&gpu_u);
    let cu = round2(total_min / 60.0 * rate);
    let measured = is_l4 && ktx2_files == 0;
    let mut notes = Vec::new();
    if is_g4 && trellis_parts > 0 {
        notes.push("Card G4: chạy theo số đo ~50 giây/mảnh, nạp model chưa đo nên tạm theo L4".to_string());
    } else if !is_l4 {
        notes.push(format!("Card {gpu_u} chưa có số đo, ước tính thời gian theo L4"));
    }
    if ktx2_files > 0 {
        notes.push("Nén KTX2 theo số đo trên T4 (~90 phút/tệp), card khác chưa đo".to_string());
    }
    if warm {
        notes.push("Máy mây đang mở sẵn, không tốn thời gian nạp".to_string());
    }
    CloudEstimate {
        bundle_mode: bundle_mode.to_string(),
        bundle_label: bundle_label.to_string(),
        trellis_parts,
        ktx2_files,
        gpu: gpu_u,
        rate_cu_h: rate,
        load_min: round2(load_min),
        run_min: round2(run_min),
        total_min,
        cu,
        measured,
        note: notes.join(" · "),
    }
}

// --- Đường dẫn mặc định ---

pub fn default_cloud_state_dir() -> PathBuf {
    std::env::var("LOCALAPPDATA")
        .ok()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .map(|s| PathBuf::from(s).join("Selorson-Cloud"))
        .unwrap_or_else(|| std::env::temp_dir().join("Selorson-Cloud"))
}

/// Tệp anh tạo (nút «Em đã bấm Cho phép») để cầu nối gửi Enter cho `colab drivemount`; nằm cạnh `session.lock`.
pub const DRIVE_ACK_FILE: &str = "drive_consent.ack";
/// Toàn bộ output cầu nối (stdout + stderr, đã lọc token) để biết lý do hụt card / kẹt Drive.
pub const BRIDGE_LOG_FILE: &str = "bridge.log";
const BRIDGE_LOG_MAX_BYTES: u64 = 2 * 1024 * 1024;

/// Đầu mỗi lượt: log quá 2 MB thì đổi sang `bridge.log.1` (giữ 1 bản cũ).
fn rotate_bridge_log(path: &Path) {
    if std::fs::metadata(path).is_ok_and(|m| m.len() > BRIDGE_LOG_MAX_BYTES) {
        let _ = std::fs::rename(path, path.with_extension("log.1"));
    }
}

/// Ghi 1 dòng (đã lọc `Bearer …` / `#token`); lỗi ghi log không được làm hỏng lượt chạy.
fn append_bridge_log(path: &Path, stream: &str, line: &str) {
    use std::io::Write;
    let line = line.trim_end();
    if line.is_empty() {
        return;
    }
    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(path) {
        let ts = chrono::Local::now().format("%Y-%m-%d %H:%M:%S");
        // Ghi trọn dòng bằng 1 lần write: stdout và stderr ghi song song, `writeln!` chia nhỏ sẽ chen nhau giữa dòng.
        let _ = f.write_all(format!("{ts} [{stream}] {}\n", redact_comfy_secrets(line, None)).as_bytes());
    }
}

pub fn default_colab_python_path() -> PathBuf {
    std::env::var("APPDATA")
        .ok()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .map(|s| {
            PathBuf::from(s)
                .join("uv")
                .join("tools")
                .join("google-colab-cli")
                .join("Scripts")
                .join("python.exe")
        })
        .unwrap_or_else(|| {
            PathBuf::from(r"C:\Users\Admin\AppData\Roaming\uv\tools\google-colab-cli\Scripts\python.exe")
        })
}

pub fn default_bridge_script_path() -> PathBuf {
    PathBuf::from(r"E:\Selorson-Ecosystem\cloud\colab_ssh_bridge.py")
}

pub fn is_pid_alive(pid: u32) -> bool {
    if pid == 0 {
        return false;
    }
    if pid == std::process::id() {
        return true;
    }
    #[cfg(windows)]
    {
        const PROCESS_QUERY_LIMITED_INFORMATION: u32 = 0x1000;
        const STILL_ACTIVE: u32 = 259;
        const ERROR_ACCESS_DENIED: u32 = 5;
        #[link(name = "kernel32")]
        unsafe extern "system" {
            fn OpenProcess(dwDesiredAccess: u32, bInheritHandle: i32, dwProcessId: u32) -> isize;
            fn GetExitCodeProcess(hProcess: isize, lpExitCode: *mut u32) -> i32;
            fn CloseHandle(hObject: isize) -> i32;
            fn GetLastError() -> u32;
        }
        unsafe {
            let handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
            if handle == 0 {
                return GetLastError() == ERROR_ACCESS_DENIED;
            }
            let mut code: u32 = 0;
            let ok = GetExitCodeProcess(handle, &mut code);
            let _ = CloseHandle(handle);
            ok != 0 && code == STILL_ACTIVE
        }
    }
    #[cfg(not(windows))]
    {
        false
    }
}

#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct SharedLockView {
    pub owner: String,
    pub pid: u32,
    pub mode: String,
    pub started_at: Option<String>,
    pub alive: bool,
    pub held_by_other_app: bool,
}

pub fn inspect_shared_lock_file(lock_path: &Path) -> Option<SharedLockView> {
    let raw = std::fs::read_to_string(lock_path).ok()?;
    let v: Value = serde_json::from_str(&raw).ok()?;
    let owner = v.get("owner").and_then(Value::as_str).unwrap_or("unknown").trim().to_string();
    let pid = v.get("pid").and_then(Value::as_u64).unwrap_or(0) as u32;
    // Không đọc được danh tính (bị từ chối quyền) thì coi như còn sống cho an toàn.
    let alive = pid > 0
        && is_pid_alive(pid)
        && (pid == std::process::id() || crate::child_procs::process_identity(pid).is_none() || is_bridge_python(pid));
    Some(SharedLockView {
        held_by_other_app: alive && !owner.eq_ignore_ascii_case(OWNER_AKUNARCH),
        owner,
        pid,
        mode: v.get("mode").and_then(Value::as_str).unwrap_or("").to_string(),
        started_at: v.get("started_at").and_then(Value::as_str).map(str::to_string),
        alive,
    })
}

/// Cầu nối mồ côi chỉ được giết khi pid đúng là tiến trình Python (chống pid đã bị cấp lại cho app khác).
fn is_bridge_python(pid: u32) -> bool {
    crate::child_procs::process_identity(pid).is_some_and(|p| {
        let exe = p.exe.to_ascii_lowercase();
        exe.ends_with("python.exe") || exe.ends_with("pythonw.exe")
    })
}

pub fn parse_selorson_event_line(raw_line: &str) -> Option<Value> {
    let rest = raw_line.trim().strip_prefix("SELORSON_EVENT=")?;
    let parsed: Value = serde_json::from_str(rest).ok()?;
    parsed.get("step").and_then(Value::as_str)?;
    Some(parsed)
}

/// Chỉ nhận link `https://` sạch (bỏ `#fragment`, không user/pass) để hiện nút mở lại trang cho phép Drive.
pub fn sanitize_drive_consent_url(raw: &str) -> Option<String> {
    let trimmed = raw.trim();
    let without_frag = trimmed.split('#').next().unwrap_or(trimmed).trim();
    if !without_frag.starts_with("https://") || without_frag.chars().any(char::is_whitespace) {
        return None;
    }
    let parsed = reqwest::Url::parse(without_frag).ok()?;
    if !parsed.username().is_empty() || parsed.password().is_some() {
        return None;
    }
    Some(without_frag.to_string())
}

// --- Trạng thái Làn Remote dùng chung giữa hàng đợi GPU và cầu nối ---

#[derive(Debug, Clone, Default, PartialEq)]
pub struct CloudMeter {
    pub gpu_started_unix: Option<f64>,
    pub rate_cu_h: f64,
    pub budget_cu: f64,
    pub budget_paused: bool,
    pub keep_alive_until_unix: Option<f64>,
}

/// Anh chọn việc nào thì chỉ việc đó được Làn Remote nhận (không bao giờ tự đẩy tất cả).
#[derive(Default)]
pub struct CloudLaneState {
    approved: Mutex<Vec<i64>>,
    ephemeral: Mutex<Option<ResolvedRemoteEndpoint>>,
    meter: Mutex<CloudMeter>,
    ktx2_active: AtomicUsize,
    keepalive_epoch: AtomicU64,
    notifier: std::sync::OnceLock<Box<dyn Fn() + Send + Sync>>,
    /// Đang có lượt mây (khởi động hoặc chạy): cấm đổi cách nối giữa chừng (làm mồ côi máy mây).
    session_live: std::sync::atomic::AtomicBool,
}

impl CloudLaneState {
    pub fn set_notifier(&self, f: Box<dyn Fn() + Send + Sync>) {
        let _ = self.notifier.set(f);
    }

    pub fn set_session_live(&self, live: bool) {
        self.session_live.store(live, Ordering::SeqCst);
    }

    pub fn session_live(&self) -> bool {
        self.session_live.load(Ordering::SeqCst)
    }

    pub fn notify_change(&self) {
        if let Some(f) = self.notifier.get() {
            f();
        }
    }

    pub fn approve(&self, ids: &[i64]) -> usize {
        let mut g = self.approved.lock().unwrap_or_else(|e| e.into_inner());
        let mut added = 0;
        for id in ids {
            if !g.contains(id) {
                g.push(*id);
                added += 1;
            }
        }
        drop(g);
        self.cancel_keep_alive();
        added
    }

    pub fn is_approved(&self, id: i64) -> bool {
        self.approved.lock().unwrap_or_else(|e| e.into_inner()).contains(&id)
    }

    pub fn remove_approved(&self, id: i64) {
        self.approved.lock().unwrap_or_else(|e| e.into_inner()).retain(|x| *x != id);
    }

    pub fn approved_ids(&self) -> Vec<i64> {
        self.approved.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }

    /// Giữ lại đúng những id còn `queued` (việc anh hủy giữa chừng không được giữ máy mây sống mãi).
    pub fn retain_approved(&self, still_queued: &dyn Fn(i64) -> bool) {
        self.approved.lock().unwrap_or_else(|e| e.into_inner()).retain(|id| still_queued(*id));
    }

    pub fn clear_approved(&self) {
        self.approved.lock().unwrap_or_else(|e| e.into_inner()).clear();
    }

    pub fn has_pending_work(&self) -> bool {
        !self.approved.lock().unwrap_or_else(|e| e.into_inner()).is_empty()
            || self.ktx2_active.load(Ordering::SeqCst) > 0
    }

    pub fn ktx2_begin(&self) {
        self.ktx2_active.fetch_add(1, Ordering::SeqCst);
        self.cancel_keep_alive();
    }

    pub fn ktx2_end(&self) {
        let _ = self
            .ktx2_active
            .fetch_update(Ordering::SeqCst, Ordering::SeqCst, |v| Some(v.saturating_sub(1)));
    }

    pub fn set_ephemeral(&self, ep: Option<ResolvedRemoteEndpoint>) {
        *self.ephemeral.lock().unwrap_or_else(|e| e.into_inner()) = ep;
    }

    pub fn ephemeral(&self) -> Option<ResolvedRemoteEndpoint> {
        self.ephemeral.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }

    pub fn meter(&self) -> CloudMeter {
        self.meter.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }

    pub fn start_meter(&self, rate_cu_h: f64) {
        let mut m = self.meter.lock().unwrap_or_else(|e| e.into_inner());
        if m.gpu_started_unix.is_none() {
            m.gpu_started_unix = Some(now_unix());
        }
        if rate_cu_h > 0.0 {
            m.rate_cu_h = rate_cu_h;
        }
    }

    pub fn provisional_cu(&self) -> f64 {
        let m = self.meter();
        let Some(t0) = m.gpu_started_unix else {
            return 0.0;
        };
        let rate = if m.rate_cu_h > 0.0 { m.rate_cu_h } else { L4_RATE_CU_PER_HOUR };
        round2((now_unix() - t0).max(0.0) / 3600.0 * rate)
    }

    /// Trần chi của lượt mới = phần đã tiêu + trần mỗi lượt (máy đang mở sẵn vẫn tính tiếp từ lúc có card).
    pub fn arm_budget(&self, per_push_budget_cu: f64) {
        let spent = self.provisional_cu();
        let mut m = self.meter.lock().unwrap_or_else(|e| e.into_inner());
        m.budget_cu = round2(spent + per_push_budget_cu.max(0.1));
        m.budget_paused = false;
    }

    /// `true` khi đã tiêu vượt trần: đánh dấu tạm dừng để Làn Remote không nhận việc kế (hỏi anh).
    pub fn check_budget_pause(&self) -> bool {
        let spent = self.provisional_cu();
        let mut m = self.meter.lock().unwrap_or_else(|e| e.into_inner());
        if m.budget_cu > 0.0 && spent > m.budget_cu + 1e-6 {
            m.budget_paused = true;
        }
        m.budget_paused
    }

    pub fn raise_budget(&self, extra_cu: f64) -> f64 {
        let spent = self.provisional_cu();
        let mut m = self.meter.lock().unwrap_or_else(|e| e.into_inner());
        let add = if extra_cu.is_finite() && extra_cu >= 0.1 { extra_cu.min(50.0) } else { 1.0 };
        m.budget_cu = round2(m.budget_cu.max(spent) + add);
        m.budget_paused = false;
        m.budget_cu
    }

    pub fn reset_meter(&self) {
        *self.meter.lock().unwrap_or_else(|e| e.into_inner()) = CloudMeter::default();
        self.cancel_keep_alive();
    }

    pub fn keepalive_epoch(&self) -> u64 {
        self.keepalive_epoch.load(Ordering::SeqCst)
    }

    pub fn set_keep_alive_until(&self, until: Option<f64>) {
        self.meter.lock().unwrap_or_else(|e| e.into_inner()).keep_alive_until_unix = until;
    }

    pub fn cancel_keep_alive(&self) {
        self.keepalive_epoch.fetch_add(1, Ordering::SeqCst);
        self.set_keep_alive_until(None);
    }
}

// --- Bảng xác nhận trước khi đẩy ---

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct CloudPushItem {
    pub kind: String,
    pub job_id: Option<i64>,
    pub path: String,
    pub label: String,
    pub size_mb: Option<f64>,
    pub ok: bool,
    pub issue: Option<String>,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct CloudPushPreview {
    pub items: Vec<CloudPushItem>,
    pub estimate: CloudEstimate,
    pub budget_cu: f64,
    pub balance_cu: Option<f64>,
    pub connect_mode: String,
    pub warm_reuse: bool,
    pub lock_owner_other: Option<String>,
    pub can_push: bool,
    pub block_reason: Option<String>,
}

#[derive(Debug, Clone, Default, serde::Deserialize)]
pub struct CloudPushRequest {
    #[serde(default)]
    pub job_ids: Vec<i64>,
    #[serde(default)]
    pub ktx2_paths: Vec<String>,
    #[serde(default)]
    pub skip_drive_once: bool,
    #[serde(default)]
    pub dry_run: bool,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Ktx2Candidate {
    pub path: String,
    pub rel_path: String,
    pub size_mb: f64,
    pub uses_ktx2: Option<bool>,
    pub has_master: bool,
}

/// `.glb` bản chạy của dự án (gốc dự án + `clockwork/`), bỏ `_master`, `parts`, `comfy` (Blender cần JPEG ở đó).
pub fn list_ktx2_candidates(project_folder: &Path) -> Vec<Ktx2Candidate> {
    let mut out = Vec::new();
    for dir in [project_folder.to_path_buf(), project_folder.join("clockwork")] {
        let Ok(entries) = std::fs::read_dir(&dir) else {
            continue;
        };
        let mut files: Vec<PathBuf> = entries
            .flatten()
            .map(|e| e.path())
            .filter(|p| {
                p.is_file()
                    && p.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("glb"))
            })
            .collect();
        files.sort();
        for p in files {
            let size = std::fs::metadata(&p).map(|m| m.len()).unwrap_or(0);
            let name = p.file_name().map(|n| n.to_owned()).unwrap_or_default();
            out.push(Ktx2Candidate {
                rel_path: p
                    .strip_prefix(project_folder)
                    .map(|r| r.to_string_lossy().to_string())
                    .unwrap_or_else(|_| p.to_string_lossy().to_string()),
                path: p.to_string_lossy().to_string(),
                size_mb: round2(size as f64 / 1_048_576.0),
                uses_ktx2: glb_uses_ktx2_basisu(&p),
                has_master: dir.join("_master").join(&name).is_file(),
            });
        }
    }
    out
}

fn path_within(file: &Path, root: &Path) -> bool {
    let (Ok(f), Ok(r)) = (std::fs::canonicalize(file), std::fs::canonicalize(root)) else {
        return false;
    };
    let fs = f.to_string_lossy().to_ascii_lowercase();
    let rs = r.to_string_lossy().to_ascii_lowercase();
    fs.starts_with(&format!("{}{}", rs.trim_end_matches(['\\', '/']), std::path::MAIN_SEPARATOR))
}

/// Kiểm 1 tệp được tick để nén KTX2 trên mây; trả `None` nếu hợp lệ.
pub fn ktx2_path_issue(path: &Path, projects_root: &Path, manual_trycloudflare: bool) -> Option<String> {
    if !path.is_file() {
        return Some("Không tìm thấy tệp".to_string());
    }
    if !path.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("glb")) {
        return Some("Chỉ nén được tệp .glb".to_string());
    }
    if !path_within(path, projects_root) {
        return Some("Tệp nằm ngoài kho dự án Akunarch".to_string());
    }
    let parent = path
        .parent()
        .and_then(|p| p.file_name())
        .and_then(|n| n.to_str())
        .unwrap_or("")
        .to_ascii_lowercase();
    if matches!(parent.as_str(), "_master" | "history" | "parts" | "comfy") {
        return Some(format!("Không nén tệp trong thư mục {parent}/ (bản gốc / chi tiết cho Blender)"));
    }
    match glb_uses_ktx2_basisu(path) {
        Some(true) => return Some("Đã là bản nén KTX2".to_string()),
        None => return Some("Không phải .glb glTF 2.0 hợp lệ".to_string()),
        Some(false) => {}
    }
    let size = std::fs::metadata(path).map(|m| m.len()).unwrap_or(0);
    if size > MAX_KTX2_UPLOAD_BYTES {
        return Some("Tệp lớn hơn 512 MiB (trần trạm mây)".to_string());
    }
    if manual_trycloudflare && size > MAX_TRYCLOUDFLARE_UPLOAD_BYTES {
        return Some(
            "Đường dán tay trycloudflare chỉ gửi được tệp ≤ 95 MB — chuyển sang Tự động (SSH), app không tự nén nhỏ"
                .to_string(),
        );
    }
    None
}

// --- Tiến độ hiển thị ---

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Ktx2ItemStatus {
    pub path: String,
    pub name: String,
    pub status: String,
    pub message: String,
    pub bytes_before: Option<u64>,
    pub bytes_after: Option<u64>,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct CloudProgress {
    pub active: bool,
    pub step: String,
    pub message: String,
    pub connect_mode: String,
    pub bundle_mode: Option<String>,
    pub accelerator: Option<String>,
    pub rate_cu_h: f64,
    pub gpu_started_unix: Option<f64>,
    pub provisional_cu: f64,
    pub budget_cu: f64,
    pub done_gib: Option<f64>,
    pub total_gib: Option<f64>,
    pub backoff_wait_s: Option<u64>,
    pub backoff_attempt: Option<u64>,
    pub backoff_until_unix: Option<f64>,
    pub tried_gpus: Vec<String>,
    pub drive_consent_url: Option<String>,
    pub drive_deadline_unix: Option<f64>,
    pub keep_alive_until_unix: Option<f64>,
    pub outbox_day_dir: Option<String>,
    pub cu_spent: Option<f64>,
    pub remaining_sessions: Option<u64>,
    pub lock_owner: Option<String>,
    pub action_required: Option<String>,
    pub error_code: Option<String>,
    pub approved_job_ids: Vec<i64>,
    pub last_job_ids: Vec<i64>,
    pub last_ktx2_paths: Vec<String>,
    pub ktx2_items: Vec<Ktx2ItemStatus>,
}

impl Default for CloudProgress {
    fn default() -> Self {
        Self {
            active: false,
            step: "idle".to_string(),
            message: String::new(),
            connect_mode: "ssh".to_string(),
            bundle_mode: None,
            accelerator: None,
            rate_cu_h: L4_RATE_CU_PER_HOUR,
            gpu_started_unix: None,
            provisional_cu: 0.0,
            budget_cu: 0.0,
            done_gib: None,
            total_gib: None,
            backoff_wait_s: None,
            backoff_attempt: None,
            backoff_until_unix: None,
            tried_gpus: Vec::new(),
            drive_consent_url: None,
            drive_deadline_unix: None,
            keep_alive_until_unix: None,
            outbox_day_dir: None,
            cu_spent: None,
            remaining_sessions: None,
            lock_owner: None,
            action_required: None,
            error_code: None,
            approved_job_ids: Vec::new(),
            last_job_ids: Vec::new(),
            last_ktx2_paths: Vec::new(),
            ktx2_items: Vec::new(),
        }
    }
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct CloudAccountStatus {
    pub ok: bool,
    pub python_ok: bool,
    pub python_path: String,
    pub bridge_script_ok: bool,
    pub balance_cu: Option<f64>,
    pub rate_cu_h: f64,
    pub sessions_count: usize,
    pub usage_cached: bool,
    pub lock: Option<SharedLockView>,
    pub error: Option<String>,
    pub checked_at_unix: f64,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct CloudStopResult {
    pub ok: bool,
    pub message: String,
}

#[derive(Debug, Clone, Default)]
pub struct CloudBridgeOverrides {
    pub state_dir: Option<PathBuf>,
    pub python_exe: Option<PathBuf>,
    pub bridge_script: Option<PathBuf>,
    pub colab_exe: Option<PathBuf>,
    pub projects_root: Option<PathBuf>,
    pub local_port: Option<u16>,
    pub stop_grace_ms: Option<u64>,
    pub ktx2_poll_ms: Option<u64>,
    pub extra_env: Vec<(String, String)>,
}

struct BridgeInner {
    progress: CloudProgress,
    bridge_pid: Option<u32>,
    warm_bundle: Option<String>,
    pending_jobs: Vec<i64>,
    pending_ktx2: Vec<PathBuf>,
    account: Option<(Instant, CloudAccountStatus)>,
}

type ProgressNotifier = Box<dyn Fn(CloudProgress) + Send + Sync>;

pub struct CloudBridge {
    queue: GpuJobQueue,
    inner: Mutex<BridgeInner>,
    epoch: AtomicU64,
    stopping: std::sync::atomic::AtomicBool,
    cancel_notify: Notify,
    notifier: std::sync::OnceLock<ProgressNotifier>,
    overrides: Mutex<CloudBridgeOverrides>,
}

fn lock<T>(m: &Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

impl CloudBridge {
    pub fn new(queue: GpuJobQueue) -> Arc<Self> {
        let bridge = Arc::new(Self {
            queue,
            inner: Mutex::new(BridgeInner {
                progress: CloudProgress::default(),
                bridge_pid: None,
                warm_bundle: None,
                pending_jobs: Vec::new(),
                pending_ktx2: Vec::new(),
                account: None,
            }),
            epoch: AtomicU64::new(0),
            stopping: std::sync::atomic::AtomicBool::new(false),
            cancel_notify: Notify::new(),
            notifier: std::sync::OnceLock::new(),
            overrides: Mutex::new(CloudBridgeOverrides::default()),
        });
        // Hàng đợi báo về khi Làn Remote cạn / chạm trần / giữ máy chờ duyệt để thanh tiến độ cập nhật tức thì.
        let weak = Arc::downgrade(&bridge);
        bridge.queue.cloud().set_notifier(Box::new(move || {
            if let Some(b) = weak.upgrade() {
                b.on_lane_change();
            }
        }));
        bridge
    }

    #[doc(hidden)]
    pub fn set_overrides(&self, ov: CloudBridgeOverrides) {
        *lock(&self.overrides) = ov;
    }

    pub fn set_progress_notifier(&self, f: ProgressNotifier) {
        let _ = self.notifier.set(f);
    }

    fn ov(&self) -> CloudBridgeOverrides {
        lock(&self.overrides).clone()
    }

    fn state_dir(&self) -> PathBuf {
        self.ov().state_dir.unwrap_or_else(default_cloud_state_dir)
    }

    fn python_path(&self, cfg: &ComfyCloudConfig) -> PathBuf {
        self.ov().python_exe.unwrap_or_else(|| {
            let p = cfg.python_path.trim();
            if p.is_empty() { default_colab_python_path() } else { PathBuf::from(p) }
        })
    }

    fn bridge_script(&self) -> PathBuf {
        self.ov().bridge_script.unwrap_or_else(default_bridge_script_path)
    }

    fn projects_root(&self) -> PathBuf {
        self.ov().projects_root.unwrap_or_else(crate::db::akunarch_projects_root)
    }

    /// Ảnh chụp tiến độ kèm số đo trần chi/giữ máy lấy trực tiếp từ Làn Remote.
    pub fn progress_snapshot(&self) -> CloudProgress {
        let mut p = lock(&self.inner).progress.clone();
        let lane = self.queue.cloud();
        let m = lane.meter();
        p.approved_job_ids = lane.approved_ids();
        p.provisional_cu = lane.provisional_cu();
        if m.budget_cu > 0.0 {
            p.budget_cu = m.budget_cu;
        }
        p.keep_alive_until_unix = m.keep_alive_until_unix;
        if p.gpu_started_unix.is_none() {
            p.gpu_started_unix = m.gpu_started_unix;
        }
        if m.budget_paused && p.active {
            p.step = "budget_exceeded".to_string();
            p.action_required = Some("budget_exceeded".to_string());
            p.message = format!(
                "⚠️ Lượt này đã chạm trần chi ({:.2} / {:.2} CU) — đã tạm dừng việc kế để hỏi anh.",
                p.provisional_cu, m.budget_cu
            );
        } else if m.keep_alive_until_unix.is_some() && p.active && p.step == "ready" {
            p.step = "keep_alive".to_string();
            p.message = "🟢 Đã tải xong kết quả chờ anh duyệt · đang giữ máy mây để đẩy thêm không phải nạp lại".to_string();
        } else if p.active
            && p.step == "ready"
            && self.queue.remote_batch_failed()
            && !lane.has_pending_work()
            && self.queue.running_remote_job_ids().is_empty()
        {
            p.message = "⚠️ Có việc lỗi trên mây — máy vẫn đang mở: anh đẩy lại món lỗi hoặc bấm ⏹ Dừng & trả máy ngay".to_string();
        }
        p
    }

    /// Dán tay không có cầu nối báo `released`: trả máy xong (đồng hồ CU về 0, hết việc) thì tự khép lượt.
    fn on_lane_change(&self) {
        let lane = self.queue.cloud();
        let idle = lane.meter().gpu_started_unix.is_none()
            && !lane.has_pending_work()
            && self.queue.running_remote_job_ids().is_empty();
        {
            let mut g = lock(&self.inner);
            if g.progress.connect_mode == "manual" && g.progress.active && idle {
                lane.set_session_live(false);
                g.progress.active = false;
                g.progress.step = "released".to_string();
                g.progress.message = "✅ Đã gửi lệnh sao lưu Drive & tắt máy Colab (đường dán tay)".to_string();
            }
        }
        self.emit();
    }

    fn emit(&self) {
        if let Some(f) = self.notifier.get() {
            f(self.progress_snapshot());
        }
    }

    fn update(&self, f: impl FnOnce(&mut CloudProgress)) {
        f(&mut lock(&self.inner).progress);
        self.emit();
    }

    fn bridge_alive(&self) -> Option<u32> {
        lock(&self.inner).bridge_pid.filter(|p| is_pid_alive(*p))
    }

    /// Anh báo đã bấm «Cho phép» Drive → tạo tệp ack, cầu nối gửi Enter rồi tự kiểm Drive đã gắn thật chưa.
    pub fn ack_drive_consent(&self) -> Result<(), String> {
        if lock(&self.inner).progress.drive_consent_url.is_none() {
            return Err("Chưa có bước xin quyền Google Drive nào đang chờ.".to_string());
        }
        let ack = self.state_dir().join(DRIVE_ACK_FILE);
        std::fs::write(&ack, "ok").map_err(|e| format!("Không ghi được tệp báo cho phép Drive: {e}"))?;
        self.update(|p| p.message = "✅ Đã báo cầu nối — đang xác nhận quyền Drive với Google…".to_string());
        Ok(())
    }

    pub fn dismiss(&self) {
        let mut g = lock(&self.inner);
        if !g.progress.active {
            g.progress = CloudProgress::default();
        }
        drop(g);
        self.emit();
    }

    /// Số dư CU + phiên đang mở + khóa chung (đọc `colab usage` tối đa 1 lần / 60 giây).
    pub async fn account_status(&self, force_refresh: bool) -> CloudAccountStatus {
        let cfg = self.queue.get_cloud_config().unwrap_or_default();
        let py = self.python_path(&cfg);
        let script = self.bridge_script();
        let lock_path = self.state_dir().join("session.lock");
        let live_lock = inspect_shared_lock_file(&lock_path);
        if !force_refresh {
            if let Some((ts, cached)) = lock(&self.inner).account.clone() {
                if ts.elapsed() < USAGE_POLL_MIN_INTERVAL {
                    return CloudAccountStatus { usage_cached: true, lock: live_lock, ..cached };
                }
            }
        }
        let base = CloudAccountStatus {
            ok: false,
            python_ok: py.is_file(),
            python_path: py.to_string_lossy().to_string(),
            bridge_script_ok: script.is_file(),
            balance_cu: None,
            rate_cu_h: 0.0,
            sessions_count: 0,
            usage_cached: false,
            lock: live_lock,
            error: None,
            checked_at_unix: now_unix(),
        };
        if !base.python_ok || !base.bridge_script_ok {
            return CloudAccountStatus {
                error: Some(if base.python_ok {
                    format!("Chưa thấy colab_ssh_bridge.py ({})", script.display())
                } else {
                    format!("Chưa thấy Python google-colab-cli ({})", py.display())
                }),
                ..base
            };
        }
        let mut args = vec![
            script.to_string_lossy().to_string(),
            "status".to_string(),
            "--json".to_string(),
            "--lock-file".to_string(),
            lock_path.to_string_lossy().to_string(),
        ];
        let ov = self.ov();
        if let Some(ce) = &ov.colab_exe {
            args.extend(["--colab-exe".to_string(), ce.to_string_lossy().to_string()]);
        }
        let out = run_bridge_cli(&py, &args, &ov.extra_env, 60).await;
        let status = match out {
            Ok((_, stdout)) => {
                match stdout.lines().rev().find(|l| l.trim_start().starts_with('{')).map(serde_json::from_str::<Value>) {
                    Some(Ok(v)) => CloudAccountStatus {
                        ok: v.get("ok").and_then(Value::as_bool).unwrap_or(false),
                        balance_cu: v.get("balance_cu").and_then(Value::as_f64),
                        rate_cu_h: v.get("rate_cu_h").and_then(Value::as_f64).unwrap_or(0.0),
                        sessions_count: v.get("sessions").and_then(Value::as_array).map(Vec::len).unwrap_or(0),
                        usage_cached: v.get("usage_cached").and_then(Value::as_bool).unwrap_or(false),
                        error: v
                            .get("error")
                            .and_then(Value::as_str)
                            .filter(|s| !s.trim().is_empty())
                            .map(|s| redact_comfy_secrets(s, None)),
                        ..base
                    },
                    _ => CloudAccountStatus {
                        error: Some("Cầu nối không trả JSON trạng thái hợp lệ".to_string()),
                        ..base
                    },
                }
            }
            Err(e) => CloudAccountStatus { error: Some(e), ..base },
        };
        lock(&self.inner).account = Some((Instant::now(), status.clone()));
        status
    }

    fn cached_balance(&self) -> Option<f64> {
        lock(&self.inner).account.as_ref().and_then(|(_, s)| s.balance_cu)
    }

    /// Kiểm từng món được tick + ước tính CU. Dùng cho cả bảng xác nhận (`dry_run`) lẫn lúc đẩy thật.
    pub fn build_preview(&self, req: &CloudPushRequest) -> Result<CloudPushPreview, String> {
        let cfg = self.queue.get_cloud_config()?;
        let manual = cfg.connect_mode == "manual";
        let manual_cf = manual
            && parse_remote_comfy_url(&cfg.remote_url).map(|u| u.is_trycloudflare).unwrap_or(false);
        let mut items = Vec::new();
        let approved = self.queue.cloud().approved_ids();
        let pending = lock(&self.inner).pending_jobs.clone();
        let mut seen = std::collections::HashSet::new();
        for &id in &req.job_ids {
            if !seen.insert(id) {
                continue;
            }
            let mut item = CloudPushItem {
                kind: "trellis".to_string(),
                job_id: Some(id),
                path: String::new(),
                label: format!("Việc #{id}"),
                size_mb: None,
                ok: false,
                issue: None,
            };
            match self.queue.get_job(id) {
                Err(_) => item.issue = Some("Không thấy việc này trong hàng đợi".to_string()),
                Ok(job) => {
                    let s = |k: &str| job.payload.get(k).and_then(Value::as_str).unwrap_or("").trim().to_string();
                    item.path = s("image");
                    if !s("prefix").is_empty() {
                        item.label = format!("#{id} · {}", s("prefix"));
                    }
                    item.issue = if job.status != "queued" {
                        Some(format!("Việc đang ở trạng thái {}", job.status))
                    } else if !is_remote_comfy_job(&job.worker_kind, &job.payload) {
                        Some("Việc này xếp cho Máy nhà, không phải Làn Colab".to_string())
                    } else if approved.contains(&id) || pending.contains(&id) {
                        Some("Đã đẩy lên mây, đang chờ chạy".to_string())
                    } else if s("workflow").is_empty() || !Path::new(&s("workflow")).is_file() {
                        Some("Thiếu tệp workflow .api.json".to_string())
                    } else if !item.path.is_empty() && !Path::new(&item.path).is_file() {
                        Some("Thiếu ảnh nền trắng đầu vào".to_string())
                    } else {
                        None
                    };
                }
            }
            item.ok = item.issue.is_none();
            items.push(item);
        }
        let projects_root = self.projects_root();
        let in_flight: Vec<String> = {
            let g = lock(&self.inner);
            g.pending_ktx2
                .iter()
                .map(|p| p.to_string_lossy().to_ascii_lowercase())
                .chain(
                    g.progress
                        .ktx2_items
                        .iter()
                        .filter(|i| i.status != "done" && i.status != "failed")
                        .map(|i| i.path.to_ascii_lowercase()),
                )
                .collect()
        };
        let mut seen_p = std::collections::HashSet::new();
        for raw in &req.ktx2_paths {
            let p = PathBuf::from(raw.trim());
            let key = p.to_string_lossy().to_ascii_lowercase();
            if !seen_p.insert(key.clone()) {
                continue;
            }
            let issue = if in_flight.contains(&key) {
                Some("Đang nén trên mây rồi".to_string())
            } else {
                ktx2_path_issue(&p, &projects_root, manual_cf)
            };
            items.push(CloudPushItem {
                kind: "ktx2".to_string(),
                job_id: None,
                label: p.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_default(),
                size_mb: std::fs::metadata(&p).ok().map(|m| round2(m.len() as f64 / 1_048_576.0)),
                path: p.to_string_lossy().to_string(),
                ok: issue.is_none(),
                issue,
            });
        }

        let trellis_n = items.iter().filter(|i| i.kind == "trellis" && i.ok).count();
        let ktx2_n = items.iter().filter(|i| i.kind == "ktx2" && i.ok).count();
        let warm = self.warm_reusable(&cfg, trellis_n > 0);
        let gpu = cfg.gpus.first().cloned().unwrap_or_else(|| "L4".to_string());
        let estimate = estimate_cloud_cost(trellis_n, ktx2_n, &gpu, warm);
        let lock_owner_other = if manual {
            None
        } else {
            inspect_shared_lock_file(&self.state_dir().join("session.lock"))
                .filter(|l| l.held_by_other_app)
                .map(|l| l.owner)
        };

        let block_reason = if cfg.target != "remote" {
            Some("Đang chọn chạy ở Máy nhà — chuyển sang Mây Colab trong thẻ Trạm Mây trước".to_string())
        } else if items.is_empty() {
            Some("Anh chưa tick món nào".to_string())
        } else if items.iter().any(|i| !i.ok) {
            Some("Có món chưa đủ nguyên liệu — bỏ tick hoặc sửa trước khi đẩy".to_string())
        } else if estimate.cu > cfg.budget_cu + 1e-9 {
            Some(format!(
                "Ước tính {:.2} CU vượt trần mỗi lượt {:.2} CU — bớt món hoặc nâng trần trong cài đặt",
                estimate.cu, cfg.budget_cu
            ))
        } else if manual && cfg.remote_url.trim().is_empty() {
            Some("Chế độ dán tay chưa có URL#Token".to_string())
        } else if trellis_n > 0 && self.bridge_alive().is_some() && {
            let g = lock(&self.inner);
            g.warm_bundle.as_deref().or(g.progress.bundle_mode.as_deref()) == Some("ktx2_batch")
        } {
            Some("Máy mây đang mở gói nén KTX2 (không có TRELLIS.2) — chờ xong hoặc bấm ⏹ Dừng & trả máy rồi đẩy lại".to_string())
        } else {
            None
        };

        Ok(CloudPushPreview {
            items,
            estimate,
            budget_cu: cfg.budget_cu,
            balance_cu: self.cached_balance(),
            connect_mode: cfg.connect_mode.clone(),
            warm_reuse: warm,
            lock_owner_other,
            can_push: block_reason.is_none(),
            block_reason,
        })
    }

    fn warm_reusable(&self, cfg: &ComfyCloudConfig, needs_trellis: bool) -> bool {
        if cfg.connect_mode == "manual" {
            return false;
        }
        let warm = lock(&self.inner).warm_bundle.clone();
        self.queue.cloud().ephemeral().is_some()
            && self.bridge_alive().is_some()
            && warm.is_some_and(|w| !needs_trellis || w != "ktx2_batch")
    }

    /// Bấm `☁️ Đẩy lên mây`: kiểm lại, rồi (SSH) tự bật cầu nối hoặc tái dùng máy đang mở; (dán tay) dùng URL#Token đã lưu.
    pub async fn push(self: &Arc<Self>, req: CloudPushRequest) -> Result<CloudPushPreview, String> {
        let preview = self.build_preview(&req)?;
        if req.dry_run {
            return Ok(preview);
        }
        if self.stopping.load(Ordering::SeqCst) {
            return Err("Đang dừng & trả máy — chờ xong rồi đẩy lại.".to_string());
        }
        if let Some(reason) = &preview.block_reason {
            return Err(reason.clone());
        }
        let cfg = self.queue.get_cloud_config()?;
        let job_ids: Vec<i64> = preview.items.iter().filter_map(|i| i.job_id).collect();
        let ktx2: Vec<PathBuf> = preview
            .items
            .iter()
            .filter(|i| i.kind == "ktx2")
            .map(|i| PathBuf::from(&i.path))
            .collect();
        let lane = self.queue.cloud();

        {
            let mut g = lock(&self.inner);
            g.progress.last_job_ids = job_ids.clone();
            g.progress.last_ktx2_paths = ktx2.iter().map(|p| p.to_string_lossy().to_string()).collect();
            g.progress.connect_mode = cfg.connect_mode.clone();
            g.progress.action_required = None;
            g.progress.error_code = None;
        }

        // Nhánh dán tay URL#Token (dự phòng): nối thẳng, không gọi cầu nối.
        if cfg.connect_mode == "manual" {
            let ep = {
                let conn = crate::db::open_akunarch_db_at(self.queue.db_path())?;
                resolve_remote_comfy_endpoint(&conn)?
            };
            lane.start_meter(L4_RATE_CU_PER_HOUR);
            lane.arm_budget(cfg.budget_cu);
            lane.set_session_live(true);
            self.update(|p| {
                p.active = true;
                p.step = "ready".to_string();
                p.bundle_mode = Some(preview.estimate.bundle_mode.clone());
                p.message = format!("🟢 Đang gửi {} món qua đường dán tay URL#Token…", job_ids.len() + ktx2.len());
            });
            self.dispatch_ready_work(job_ids, ktx2, ep);
            return Ok(preview);
        }

        // Máy mây đang mở sẵn đủ gói → dùng ngay, không nạp lại.
        if preview.warm_reuse {
            if let Some(ep) = lane.ephemeral() {
                lane.arm_budget(cfg.budget_cu);
                self.update(|p| {
                    p.active = true;
                    p.step = "ready".to_string();
                    p.message = format!("🟢 Tái dùng máy mây đang mở — bắt đầu {} món", job_ids.len() + ktx2.len());
                });
                self.dispatch_ready_work(job_ids, ktx2, ep);
                return Ok(preview);
            }
        }

        // Lượt đang khởi động (chờ FilmForge / dò phiên / xin card / chờ Drive / nạp model) → gom thêm;
        // đang trả máy thì báo đẩy lại sau (món gom vào lúc này sẽ không bao giờ chạy).
        let (active, step) = {
            let g = lock(&self.inner);
            (g.progress.active, g.progress.step.clone())
        };
        if active && step == "shutting_down" {
            return Err("Máy mây đang sao lưu Drive & trả máy — chờ trả xong rồi đẩy lại.".to_string());
        }
        if active && lane.ephemeral().is_none() {
            let mut g = lock(&self.inner);
            for id in job_ids {
                if !g.pending_jobs.contains(&id) {
                    g.pending_jobs.push(id);
                }
            }
            g.pending_ktx2.extend(ktx2);
            g.progress.message = format!("{} · đã gom thêm món vào lượt đang khởi động", g.progress.message);
            drop(g);
            self.emit();
            return Ok(preview);
        }

        let py = self.python_path(&cfg);
        let script = self.bridge_script();
        if !py.is_file() {
            return Err(format!(
                "Không tìm thấy Python của google-colab-cli tại {} — sửa trong thẻ Trạm Mây.",
                py.display()
            ));
        }
        if !script.is_file() {
            return Err(format!("Không tìm thấy cầu nối colab_ssh_bridge.py tại {}.", script.display()));
        }

        let my_epoch = self.epoch.fetch_add(1, Ordering::SeqCst) + 1;
        {
            let mut g = lock(&self.inner);
            g.pending_jobs = job_ids;
            g.pending_ktx2 = ktx2;
            let last_jobs = g.progress.last_job_ids.clone();
            let last_ktx2 = g.progress.last_ktx2_paths.clone();
            g.progress = CloudProgress {
                active: true,
                step: "probe_session".to_string(),
                message: "Đang dò phiên Colab…".to_string(),
                connect_mode: cfg.connect_mode.clone(),
                bundle_mode: Some(preview.estimate.bundle_mode.clone()),
                budget_cu: cfg.budget_cu,
                last_job_ids: last_jobs,
                last_ktx2_paths: last_ktx2,
                ..CloudProgress::default()
            };
        }
        lane.reset_meter();
        lane.set_session_live(true);
        self.emit();
        let this = Arc::clone(self);
        let bundle = preview.estimate.bundle_mode.clone();
        let skip_drive = !cfg.require_drive || req.skip_drive_once;
        tauri::async_runtime::spawn(async move {
            this.run_bridge(my_epoch, cfg, bundle, skip_drive, py, script).await;
        });
        Ok(preview)
    }

    /// Thả việc TRELLIS.2 đã chọn vào Làn Remote + chạy nén KTX2 (khi trạm đã sẵn sàng).
    fn dispatch_ready_work(self: &Arc<Self>, job_ids: Vec<i64>, ktx2: Vec<PathBuf>, ep: ResolvedRemoteEndpoint) {
        if !job_ids.is_empty() {
            self.queue.approve_remote_jobs(&job_ids);
        }
        if !ktx2.is_empty() {
            let this = Arc::clone(self);
            let epoch = self.epoch.load(Ordering::SeqCst);
            self.queue.cloud().ktx2_begin();
            tauri::async_runtime::spawn(async move {
                this.run_ktx2_batch(epoch, ktx2, ep).await;
                this.queue.cloud().ktx2_end();
                this.queue.release_cloud_when_idle("akunarch_ktx2_done").await;
                this.emit();
            });
        }
        self.emit();
    }

    async fn run_bridge(
        self: Arc<Self>,
        my_epoch: u64,
        cfg: ComfyCloudConfig,
        bundle: String,
        skip_drive: bool,
        py: PathBuf,
        script: PathBuf,
    ) {
        let cancelled = || self.epoch.load(Ordering::SeqCst) != my_epoch;
        let state_dir = self.state_dir();
        let _ = std::fs::create_dir_all(&state_dir);
        let lock_file = state_dir.join("session.lock");
        let conn_file = state_dir.join("conn.txt");
        let summary_file = state_dir.join("last_summary.json");

        // 1. FilmForge đang giữ mây → xếp chờ, không đụng khóa/máy của app kia.
        loop {
            if cancelled() {
                return;
            }
            match inspect_shared_lock_file(&lock_file).filter(|l| l.held_by_other_app) {
                Some(lk) => {
                    self.update(|p| {
                        p.step = "waiting_other_app".to_string();
                        p.lock_owner = Some(lk.owner.clone());
                        p.message = format!("⏳ Mây đang được {} dùng — xếp việc chờ {} trả máy…", lk.owner, lk.owner);
                    });
                    tokio::select! {
                        _ = tokio::time::sleep(Duration::from_secs(2)) => {}
                        _ = self.cancel_notify.notified() => {}
                    }
                }
                None => break,
            }
        }

        let ov = self.ov();
        let gpus = if cfg.gpus.is_empty() { "L4,G4".to_string() } else { cfg.gpus.join(",") };
        let _ = std::fs::remove_file(&conn_file);
        let bridge_log = state_dir.join(BRIDGE_LOG_FILE);
        rotate_bridge_log(&bridge_log);
        append_bridge_log(&bridge_log, "app", &format!("=== up --mode {bundle} --gpus {gpus} (drive: {})", if skip_drive { "bỏ qua" } else { "bắt buộc" }));
        let mut cmd = tokio::process::Command::new(&py);
        cmd.arg(&script)
            .args(["up", "--owner", OWNER_AKUNARCH, "--session", DEFAULT_SESSION_NAME, "--mode", &bundle, "--gpus", &gpus])
            .arg("--local-port")
            .arg(ov.local_port.unwrap_or(DEFAULT_SSH_LOCAL_PORT).to_string())
            .arg("--idle-min")
            .arg(CLOUD_WATCHDOG_IDLE_MIN.to_string())
            .arg("--conn-file")
            .arg(&conn_file)
            .arg("--summary-file")
            .arg(&summary_file)
            .arg("--lock-file")
            .arg(&lock_file)
            .arg("--drive-consent-timeout-min")
            .arg(cfg.drive_consent_timeout_min.max(1).to_string())
            .arg("--drive-ack-file")
            .arg(state_dir.join(DRIVE_ACK_FILE))
            .arg("--events")
            .env("PYTHONIOENCODING", "utf-8")
            .env("PYTHONUTF8", "1")
            .env("PYTHONUNBUFFERED", "1")
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());
        if skip_drive {
            cmd.arg("--skip-drivemount");
        }
        if let Some(ce) = &ov.colab_exe {
            cmd.arg("--colab-exe").arg(ce);
        }
        for (k, v) in &ov.extra_env {
            cmd.env(k, v);
        }
        #[cfg(windows)]
        {
            // Không gắn vào Job Object của app: app chết ngang thì cầu nối vẫn tự trả máy khi trạm hết hạn rảnh.
            cmd.creation_flags(0x0800_0000 | 0x0000_0200);
        }
        let mut child = match cmd.spawn() {
            Ok(c) => c,
            Err(e) => {
                self.finish_bridge(my_epoch, None, -1, false, Some(format!("❌ Không chạy được cầu nối mây: {e}")));
                return;
            }
        };
        let child_pid = child.id();
        {
            let mut g = lock(&self.inner);
            g.bridge_pid = child_pid;
            g.warm_bundle = None;
            g.progress.lock_owner = None;
        }
        if let Some(err_pipe) = child.stderr.take() {
            let err_log = bridge_log.clone();
            tokio::spawn(async move {
                let mut rdr = tokio::io::BufReader::new(err_pipe);
                let mut buf = Vec::new();
                while rdr.read_until(b'\n', &mut buf).await.unwrap_or(0) > 0 {
                    append_bridge_log(&err_log, "stderr", &String::from_utf8_lossy(&buf));
                    buf.clear();
                }
            });
        }

        let mut saw_released = false;
        let mut last_error: Option<String> = None;
        if let Some(out) = child.stdout.take() {
            let mut rdr = tokio::io::BufReader::new(out);
            let mut buf = Vec::new();
            loop {
                buf.clear();
                // Đã Dừng thì vẫn đọc tới hết luồng (bỏ qua sự kiện): đóng ống sớm làm cầu nối vỡ ống, bỏ bước sao lưu Drive.
                let n = rdr.read_until(b'\n', &mut buf).await.unwrap_or(0);
                if n == 0 {
                    break;
                }
                let line = String::from_utf8_lossy(&buf);
                append_bridge_log(&bridge_log, "stdout", &line);
                if cancelled() {
                    continue;
                }
                let Some(ev) = parse_selorson_event_line(&line) else {
                    continue;
                };
                let step = ev.get("step").and_then(Value::as_str).unwrap_or("").to_string();
                let num = |k: &str| ev.get(k).and_then(Value::as_f64);
                let text = |k: &str| ev.get(k).and_then(Value::as_str).unwrap_or("").to_string();
                match step.as_str() {
                    "probe_session" => self.update(|p| {
                        p.step = step.clone();
                        p.message = "Đang dò phiên Colab…".to_string();
                    }),
                    "reuse_session" => self.update(|p| {
                        p.step = step.clone();
                        p.accelerator = Some(text("accelerator"));
                        p.message = format!("Nối vô máy {} đang mở sẵn", text("accelerator"));
                    }),
                    "requesting_gpu" => self.update(|p| {
                        p.step = step.clone();
                        p.backoff_until_unix = None;
                        p.message = format!(
                            "Đang xin card {} (lần {})…",
                            text("gpu"),
                            ev.get("attempt").and_then(Value::as_u64).unwrap_or(1)
                        );
                    }),
                    "backoff" => self.update(|p| {
                        let wait = ev.get("wait_s").and_then(Value::as_u64).unwrap_or(60);
                        let attempt = ev.get("attempt").and_then(Value::as_u64).unwrap_or(1);
                        p.step = step.clone();
                        p.backoff_wait_s = Some(wait);
                        p.backoff_attempt = Some(attempt);
                        p.backoff_until_unix = Some(now_unix() + wait as f64);
                        p.message = format!("Hết card, thử lại sau {wait} giây (vòng {attempt}/3)…");
                    }),
                    "no_gpu" => self.update(|p| {
                        p.tried_gpus = ev
                            .get("tried")
                            .and_then(Value::as_array)
                            .map(|a| a.iter().filter_map(Value::as_str).map(str::to_string).collect())
                            .unwrap_or_default();
                        p.step = "shutting_down".to_string();
                        p.message = "Hết card trống — đang trả máy về 0…".to_string();
                    }),
                    "gpu_assigned" => {
                        let acc = text("accelerator");
                        let rate = num("rate_cu_h").filter(|r| *r > 0.0).unwrap_or_else(|| gpu_rate_cu_per_hour(&acc));
                        self.queue.cloud().start_meter(rate);
                        self.queue.cloud().arm_budget(cfg.budget_cu);
                        self.update(|p| {
                            p.step = step.clone();
                            p.accelerator = Some(acc.clone());
                            p.rate_cu_h = rate;
                            p.backoff_until_unix = None;
                            p.message = format!("Đã có máy {acc} ({rate:.2} CU/giờ)");
                        });
                    }
                    "drive_consent_required" => self.update(|p| {
                        let account = text("account");
                        p.step = step.clone();
                        p.drive_consent_url = sanitize_drive_consent_url(&text("url"));
                        // Lượt mở lại trang (drive_consent_retry) vẫn tính chung hạn chờ cũ của cầu nối.
                        p.drive_deadline_unix.get_or_insert(now_unix() + cfg.drive_consent_timeout_min.max(1) as f64 * 60.0);
                        p.message = format!(
                            "🔑 Anh bấm «Cho phép» Google Drive trên trình duyệt{} rồi bấm «✅ Em đã bấm Cho phép»…",
                            if account.is_empty() { String::new() } else { format!(" bằng tài khoản {account}") }
                        );
                    }),
                    "drive_consent_retry" => self.update(|p| {
                        p.step = step.clone();
                        p.message = format!(
                            "⚠️ Google chưa nhận quyền Drive (anh bấm chưa xong hoặc chọn nhầm tài khoản) — đang mở lại trang xin quyền, lượt {}…",
                            ev.get("attempt").and_then(Value::as_u64).unwrap_or(2)
                        );
                    }),
                    "drive_mounted" | "drive_skipped" => self.update(|p| {
                        p.step = step.clone();
                        p.drive_consent_url = None;
                        p.drive_deadline_unix = None;
                        p.message = if step == "drive_mounted" {
                            "Đã nối Google Drive (Selorson-Cloud-Outbox)".to_string()
                        } else {
                            "⚠️ Lượt này chạy không lưu bản sao Google Drive (theo lựa chọn của anh)".to_string()
                        };
                    }),
                    "loading_models" => self.update(|p| {
                        let (d, t) = (num("done_gib").unwrap_or(0.0), num("total_gib").unwrap_or(0.0));
                        p.step = step.clone();
                        p.done_gib = Some(d);
                        p.total_gib = Some(t);
                        p.message = format!("Đang nạp model {d:.1} / {t:.1} GiB");
                    }),
                    "ready" => {
                        let conn_res = read_and_wipe_conn_file(&conn_file);
                        match conn_res {
                            Ok(ep) => {
                                let (jobs, ktx2) = {
                                    let mut g = lock(&self.inner);
                                    g.warm_bundle = Some(bundle.clone());
                                    g.progress.step = "ready".to_string();
                                    g.progress.outbox_day_dir = Some(text("outbox_day_dir")).filter(|s| !s.is_empty());
                                    g.progress.done_gib = None;
                                    g.progress.total_gib = None;
                                    g.progress.message = "🟢 Trạm mây sẵn sàng — bắt đầu chạy các món anh đã chọn".to_string();
                                    (std::mem::take(&mut g.pending_jobs), std::mem::take(&mut g.pending_ktx2))
                                };
                                self.queue.cloud().set_ephemeral(Some(ep.clone()));
                                if jobs.is_empty() && ktx2.is_empty() {
                                    self.queue.release_cloud_when_idle("akunarch_nothing_to_do").await;
                                } else {
                                    self.dispatch_ready_work(jobs, ktx2, ep);
                                }
                            }
                            Err(e) => {
                                last_error = Some(format!("❌ {e}"));
                                let _ = child.start_kill();
                                break;
                            }
                        }
                    }
                    "shutting_down" => {
                        self.queue.cloud().set_ephemeral(None);
                        lock(&self.inner).warm_bundle = None;
                        self.update(|p| {
                            if p.tried_gpus.is_empty() {
                                p.step = step.clone();
                                p.message = "Đang sao lưu Google Drive & trả máy Colab…".to_string();
                            }
                        });
                    }
                    "released" => {
                        saw_released = true;
                        self.queue.cloud().set_ephemeral(None);
                        let rem = ev.get("remaining").and_then(Value::as_u64).unwrap_or(0);
                        let cu = num("cu_spent").unwrap_or(0.0);
                        self.update(|p| {
                            p.remaining_sessions = Some(rem);
                            p.cu_spent = Some(cu);
                        });
                    }
                    "error" => {
                        let code = text("code");
                        let msg = redact_comfy_secrets(&text("message"), None);
                        if code == "locked_by_other_owner" {
                            self.update(|p| p.lock_owner = Some(text("owner")));
                        }
                        self.update(|p| p.error_code = Some(code.clone()).filter(|c| !c.is_empty()));
                        last_error = Some(format!("❌ {msg}"));
                    }
                    _ => {}
                }
            }
        }
        let code = child.wait().await.ok().and_then(|s| s.code()).unwrap_or(-1);
        let _ = std::fs::remove_file(&conn_file);
        self.finish_bridge(my_epoch, child_pid, code, saw_released, last_error);
    }

    fn finish_bridge(&self, my_epoch: u64, child_pid: Option<u32>, code: i32, saw_released: bool, last_error: Option<String>) {
        {
            let mut g = lock(&self.inner);
            if child_pid.is_some() && g.bridge_pid == child_pid {
                g.bridge_pid = None;
            }
        }
        // Lượt đã bị Dừng/thay thế: lệnh Dừng tự ghi trạng thái, không ghi đè.
        if self.epoch.load(Ordering::SeqCst) != my_epoch {
            return;
        }
        let lane = self.queue.cloud();
        lane.set_ephemeral(None);
        lane.clear_approved();
        lane.reset_meter();
        lane.set_session_live(false);
        {
            let mut g = lock(&self.inner);
            g.warm_bundle = None;
            g.pending_jobs.clear();
            g.pending_ktx2.clear();
            let p = &mut g.progress;
            p.active = false;
            p.drive_consent_url = None;
            p.drive_deadline_unix = None;
            p.gpu_started_unix = None;
            p.backoff_until_unix = None;
            match code {
                0 => {
                    p.step = "released".to_string();
                    p.action_required = None;
                    p.message = format!(
                        "✅ Đã trả máy sạch (còn {} máy chạy) · Phiên tốn {:.2} CU",
                        p.remaining_sessions.unwrap_or(0),
                        p.cu_spent.unwrap_or(0.0)
                    );
                }
                EXIT_NO_GPU => {
                    p.step = "no_gpu".to_string();
                    p.action_required = Some("no_gpu".to_string());
                    p.message = format!(
                        "❗ Không còn card trống trong danh sách anh cho phép ({}). Anh đổi danh sách card, thử lại sau hay hủy?",
                        p.tried_gpus.join(", ")
                    );
                }
                EXIT_LOCKED_BY_OTHER => {
                    p.step = "locked".to_string();
                    p.action_required = Some("locked".to_string());
                    p.message = format!(
                        "⏳ Mây đang được {} dùng — chờ app kia trả máy rồi bấm Thử lại.",
                        p.lock_owner.clone().unwrap_or_else(|| "ứng dụng khác".to_string())
                    );
                }
                EXIT_DRIVE_CONSENT_TIMEOUT => {
                    p.step = "drive_consent_timeout".to_string();
                    p.action_required = Some("drive_consent_timeout".to_string());
                    p.message = "⏰ Quá hạn chờ anh cho phép Google Drive (đã trả máy về 0). Anh chọn: Thử lại / Chạy không lưu Drive / Hủy.".to_string();
                }
                _ => {
                    p.step = "error".to_string();
                    p.action_required = None;
                    p.message = last_error.unwrap_or_else(|| {
                        if saw_released {
                            "⚠️ Cầu nối đã trả máy nhưng còn máy chưa tắt — bấm ↻ Kiểm tra".to_string()
                        } else {
                            format!("❌ Cầu nối mây dừng bất thường (mã {code})")
                        }
                    });
                }
            }
        }
        self.emit();
    }

    /// Nút `⏹ Dừng & trả máy ngay`: hủy việc đang chạy trên mây → `POST /selorson/shutdown` → cầu nối trả máy, kiểm 0 máy.
    pub async fn stop_and_release(self: &Arc<Self>, reason: &str) -> Result<CloudStopResult, String> {
        let grace = Duration::from_millis(self.ov().stop_grace_ms.unwrap_or(20_000));
        self.stop_with_grace(reason, grace).await
    }

    async fn stop_with_grace(self: &Arc<Self>, reason: &str, grace: Duration) -> Result<CloudStopResult, String> {
        if self.stopping.swap(true, Ordering::SeqCst) {
            return Err("Đang dừng & trả máy — chờ chút.".to_string());
        }
        let res = self.stop_inner(reason, grace).await;
        // Món lỡ chen vào trong lúc dừng thì bỏ, để lượt sau không tự chạy.
        self.queue.cloud().clear_approved();
        {
            let mut g = lock(&self.inner);
            g.pending_jobs.clear();
            g.pending_ktx2.clear();
        }
        self.stopping.store(false, Ordering::SeqCst);
        res
    }

    async fn stop_inner(self: &Arc<Self>, reason: &str, grace: Duration) -> Result<CloudStopResult, String> {
        self.epoch.fetch_add(1, Ordering::SeqCst);
        self.cancel_notify.notify_waiters();
        let lane = self.queue.cloud();
        lane.clear_approved();
        {
            let mut g = lock(&self.inner);
            g.pending_jobs.clear();
            g.pending_ktx2.clear();
        }
        for id in self.queue.running_remote_job_ids() {
            let _ = self.queue.cancel_job(id);
        }
        // Theo phiên thật đang chạy, không theo cài đặt hiện tại (anh có thể vừa đổi cách nối).
        let session_mode = {
            let g = lock(&self.inner);
            if g.progress.active { g.progress.connect_mode.clone() } else { self.queue.get_cloud_config().unwrap_or_default().connect_mode }
        };
        let finish = |this: &Self, ok: bool, msg: String| {
            this.queue.cloud().set_ephemeral(None);
            this.queue.cloud().reset_meter();
            this.queue.cloud().set_session_live(false);
            {
                let mut g = lock(&this.inner);
                g.warm_bundle = None;
                g.progress.active = false;
                g.progress.action_required = None;
                g.progress.drive_consent_url = None;
                g.progress.step = if ok { "released".to_string() } else { "error".to_string() };
                g.progress.message = msg.clone();
            }
            this.emit();
            CloudStopResult { ok, message: msg }
        };

        if session_mode == "manual" && lane.ephemeral().is_none() && self.bridge_alive().is_none() {
            let res = self.queue.shutdown_cloud_endpoint(Some(reason.to_string()), true).await;
            return Ok(match res {
                Ok(r) => finish(self, r.ok, r.message),
                Err(e) => finish(self, false, format!("❌ {e}")),
            });
        }

        let lock_path = self.state_dir().join("session.lock");
        let other = inspect_shared_lock_file(&lock_path).filter(|l| l.held_by_other_app);
        let own_pid = self.bridge_alive();
        if let (Some(lk), None) = (&other, own_pid) {
            return Ok(finish(
                self,
                true,
                format!("Akunarch không giữ máy mây nào (mây đang do {} giữ, không đụng vào).", lk.owner),
            ));
        }

        let had_ephemeral = lane.ephemeral().is_some();
        if let Some(ep) = lane.ephemeral() {
            if shutdown_remote_comfy_endpoint(&ep, reason).await.is_ok() {
                let t0 = Instant::now();
                while t0.elapsed() < grace && self.bridge_alive().is_some() {
                    tokio::time::sleep(Duration::from_millis(200)).await;
                }
            }
        }
        // Còn sống (chưa `ready`, hoặc không phản hồi) → giết cầu nối; cả cầu nối mồ côi của phiên app trước.
        let orphan_pid = inspect_shared_lock_file(&lock_path)
            .filter(|l| l.alive && l.owner.eq_ignore_ascii_case(OWNER_AKUNARCH) && l.pid != std::process::id())
            .map(|l| l.pid)
            .filter(|pid| is_bridge_python(*pid));
        let mut killed = false;
        for pid in [self.bridge_alive(), orphan_pid].into_iter().flatten() {
            kill_process_tree(pid);
            killed = true;
        }
        lock(&self.inner).bridge_pid = None;
        if !killed && own_pid.is_none() && !had_ephemeral && orphan_pid.is_none() {
            return Ok(finish(self, true, "Không có máy mây nào do Akunarch mở.".to_string()));
        }
        // Kiểm lại khóa ngay trước `down`: FilmForge vừa giành mây thì không được tắt phiên chung.
        if let Some(lk) = inspect_shared_lock_file(&lock_path).filter(|l| l.held_by_other_app) {
            return Ok(finish(
                self,
                false,
                format!("⚠️ Đã dừng cầu nối nhưng {} vừa giữ mây nên chưa kiểm 0 máy — bấm ↻ Kiểm tra sau.", lk.owner),
            ));
        }
        match self.run_down().await {
            Ok(()) => Ok(finish(self, true, "✅ Đã dừng & trả máy, kiểm còn 0 máy chạy.".to_string())),
            Err(e) => Ok(finish(self, false, format!("❌ Đã dừng cầu nối nhưng chưa kiểm được 0 máy: {e}"))),
        }
    }

    async fn run_down(&self) -> Result<(), String> {
        let cfg = self.queue.get_cloud_config().unwrap_or_default();
        let ov = self.ov();
        let mut args = vec![
            self.bridge_script().to_string_lossy().to_string(),
            "down".to_string(),
            "--owner".to_string(),
            OWNER_AKUNARCH.to_string(),
            "--session".to_string(),
            DEFAULT_SESSION_NAME.to_string(),
            "--lock-file".to_string(),
            self.state_dir().join("session.lock").to_string_lossy().to_string(),
        ];
        if let Some(ce) = &ov.colab_exe {
            args.extend(["--colab-exe".to_string(), ce.to_string_lossy().to_string()]);
        }
        let (code, _) = run_bridge_cli(&self.python_path(&cfg), &args, &ov.extra_env, 120).await?;
        if code == 0 { Ok(()) } else { Err(format!("lệnh down trả mã {code}")) }
    }

    /// Đã chạm trần chi: anh bấm "Chạy tiếp" thì nâng trần thêm `extra_cu` rồi Làn Remote nhận việc kế.
    pub fn continue_over_budget(&self, extra_cu: f64) -> f64 {
        let b = self.queue.cloud().raise_budget(extra_cu);
        self.queue.wake_remote_lane();
        self.emit();
        b
    }

    /// Thoát app: còn máy mây do Akunarch mở thì trả máy (không để trừ CU).
    pub async fn shutdown_on_app_exit(self: &Arc<Self>) {
        if self.bridge_alive().is_some() || self.queue.cloud().ephemeral().is_some() {
            // Lúc thoát chờ ngắn rồi chuyển sang `down` để không bị cắt ngang giữa chừng.
            let _ = self.stop_with_grace("akunarch_app_exit", Duration::from_secs(5)).await;
        }
    }

    async fn run_ktx2_batch(&self, epoch: u64, paths: Vec<PathBuf>, ep: ResolvedRemoteEndpoint) {
        {
            let mut g = lock(&self.inner);
            for p in &paths {
                let path = p.to_string_lossy().to_string();
                g.progress.ktx2_items.retain(|i| i.path != path);
                g.progress.ktx2_items.push(Ktx2ItemStatus {
                    name: p.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_default(),
                    path,
                    status: "queued".to_string(),
                    message: "Chờ nén".to_string(),
                    bytes_before: None,
                    bytes_after: None,
                });
            }
        }
        self.emit();
        let poll = Duration::from_millis(self.ov().ktx2_poll_ms.unwrap_or(3000));
        for p in paths {
            if self.epoch.load(Ordering::SeqCst) != epoch {
                break;
            }
            if self.queue.cloud().check_budget_pause() {
                let mut g = lock(&self.inner);
                for it in g.progress.ktx2_items.iter_mut().filter(|i| i.status == "queued") {
                    it.status = "failed".to_string();
                    it.message = "⚠️ Chạm trần chi lượt này — chưa nén, anh đẩy lại khi muốn".to_string();
                }
                drop(g);
                self.emit();
                break;
            }
            let key = p.to_string_lossy().to_string();
            let set = |status: &str, message: String, before: Option<u64>, after: Option<u64>| {
                {
                    let mut g = lock(&self.inner);
                    if let Some(it) = g.progress.ktx2_items.iter_mut().find(|i| i.path == key) {
                        it.status = status.to_string();
                        it.message = message;
                        if before.is_some() {
                            it.bytes_before = before;
                        }
                        if after.is_some() {
                            it.bytes_after = after;
                        }
                    }
                }
                self.emit();
            };
            set("uploading", "Đang gửi lên mây…".to_string(), None, None);
            match compress_glb_via_cloud(&ep, &p, poll, |m| set("compressing", m, None, None)).await {
                Ok((before, after)) => set(
                    "done",
                    format!("✅ {:.1} → {:.1} MB · bản JPEG giữ ở _master/", before as f64 / 1_048_576.0, after as f64 / 1_048_576.0),
                    Some(before),
                    Some(after),
                ),
                Err(e) => set("failed", format!("❌ {}", redact_comfy_secrets(&e, ep.bearer_token.as_deref())), None, None),
            }
        }
    }
}

async fn run_bridge_cli(
    py: &Path,
    args: &[String],
    extra_env: &[(String, String)],
    timeout_s: u64,
) -> Result<(i32, String), String> {
    let mut cmd = tokio::process::Command::new(py);
    cmd.args(args)
        .env("PYTHONIOENCODING", "utf-8")
        .env("PYTHONUTF8", "1")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .kill_on_drop(true);
    for (k, v) in extra_env {
        cmd.env(k, v);
    }
    #[cfg(windows)]
    {
        cmd.creation_flags(0x0800_0000);
    }
    let out = tokio::time::timeout(Duration::from_secs(timeout_s), cmd.output())
        .await
        .map_err(|_| format!("cầu nối quá {timeout_s} giây không trả lời"))?
        .map_err(|e| format!("không chạy được cầu nối: {e}"))?;
    Ok((out.status.code().unwrap_or(-1), String::from_utf8_lossy(&out.stdout).to_string()))
}

/// Đọc `conn.txt` (`http://127.0.0.1:<cổng>#<token>`) vào RAM rồi xóa tệp ngay.
pub fn read_and_wipe_conn_file(conn_file: &Path) -> Result<ResolvedRemoteEndpoint, String> {
    let raw = std::fs::read_to_string(conn_file);
    let _ = std::fs::remove_file(conn_file);
    let raw = raw.map_err(|e| format!("Không đọc được tệp kết nối cầu nối SSH: {e}"))?;
    let (url, tok) = split_comfy_connection_input(raw.trim());
    let parsed = parse_remote_comfy_url(&url)?;
    if !parsed.is_local {
        return Err("Cầu nối SSH trả địa chỉ không phải cổng nội bộ 127.0.0.1".to_string());
    }
    let tok = tok.ok_or("Tệp kết nối cầu nối SSH thiếu khóa bảo mật")?;
    validate_remote_comfy_token(&tok)?;
    Ok(ResolvedRemoteEndpoint { parsed, bearer_token: Some(tok), auto_shutdown: true })
}

fn files_identical(a: &Path, b: &Path) -> bool {
    match (std::fs::metadata(a), std::fs::metadata(b)) {
        (Ok(ma), Ok(mb)) if ma.len() == mb.len() => {
            matches!((std::fs::read(a), std::fs::read(b)), (Ok(x), Ok(y)) if x == y)
        }
        _ => false,
    }
}

/// Giữ bản JPEG gốc ở `_master/<tên>` (đúng nếp `optimize_glb_runtime.ps1`), không bao giờ ghi đè `_master` cũ khác nội dung.
pub fn ensure_master_copy(runtime: &Path) -> Result<PathBuf, String> {
    let dir = runtime.parent().ok_or("Đường dẫn .glb không hợp lệ")?;
    let name = runtime.file_name().ok_or("Đường dẫn .glb không hợp lệ")?;
    let master = dir.join("_master").join(name);
    if master.is_file() && files_identical(&master, runtime) {
        return Ok(master);
    }
    // `_master` cũ khác nội dung → chuyển sang `_master/history/` (đổi tên, không xóa).
    let _ = archive_stale_master_glb(runtime);
    if master.is_file() {
        return Err(format!("Không chuyển được bản gốc cũ {} sang history", master.display()));
    }
    std::fs::create_dir_all(master.parent().unwrap_or(dir)).map_err(|e| format!("Không tạo được _master/: {e}"))?;
    let tmp = master.with_extension("glb.tmp");
    std::fs::copy(runtime, &tmp).map_err(|e| format!("Không chép được bản gốc vào _master/: {e}"))?;
    if !files_identical(&tmp, runtime) {
        let _ = std::fs::remove_file(&tmp);
        return Err("Chép bản gốc vào _master/ bị lệch nội dung".to_string());
    }
    std::fs::rename(&tmp, &master).map_err(|e| format!("Không đặt được bản gốc vào _master/: {e}"))?;
    Ok(master)
}

fn ktx2_http_client() -> &'static reqwest::Client {
    static CLIENT: std::sync::OnceLock<reqwest::Client> = std::sync::OnceLock::new();
    CLIENT.get_or_init(|| {
        reqwest::Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .user_agent(SELORSON_USER_AGENT)
            .connect_timeout(Duration::from_secs(10))
            .timeout(Duration::from_secs(1800))
            .build()
            .unwrap_or_default()
    })
}

/// Nén 1 tệp qua `POST /selorson/ktx2` của trạm mây; bản JPEG giữ ở `_master/`, bản KTX2 thay bản chạy. Trả (byte trước, byte sau).
pub async fn compress_glb_via_cloud(
    ep: &ResolvedRemoteEndpoint,
    runtime: &Path,
    poll: Duration,
    on_status: impl Fn(String),
) -> Result<(u64, u64), String> {
    if glb_uses_ktx2_basisu(runtime) != Some(false) {
        return Err("Tệp không phải .glb JPEG/PNG (đã nén hoặc hỏng)".to_string());
    }
    let master = ensure_master_copy(runtime)?;
    let body = tokio::fs::read(&master).await.map_err(|e| format!("Không đọc được bản gốc: {e}"))?;
    let before = body.len() as u64;
    let name = runtime.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_else(|| "model.glb".to_string());
    let base = ep.parsed.base_url.trim_end_matches('/').to_string();
    let tok = ep.bearer_token.as_deref();
    let client = ktx2_http_client();

    let resp = attach_remote_bearer(
        client
            .post(format!("{base}/selorson/ktx2"))
            .query(&[("filename", name.as_str())])
            .header(reqwest::header::CONTENT_TYPE, "application/octet-stream")
            .body(body),
        tok,
    )?
    .send()
    .await
    .map_err(|e| format!("Gửi tệp lên mây lỗi: {e}"))?;
    let code = resp.status().as_u16();
    let v: Value = resp.json().await.unwrap_or(Value::Null);
    if code != 202 && code != 200 {
        return Err(format!(
            "Trạm mây từ chối tệp (HTTP {code}): {}",
            v.get("message").or_else(|| v.get("error")).and_then(Value::as_str).unwrap_or("")
        ));
    }
    let job_id = v.get("job_id").and_then(Value::as_str).ok_or("Trạm mây không trả job_id")?.to_string();
    if !job_id.chars().all(|c| c.is_ascii_alphanumeric()) {
        return Err("job_id KTX2 không hợp lệ".to_string());
    }

    let deadline = Instant::now() + Duration::from_secs(90 * 60);
    loop {
        if Instant::now() > deadline {
            return Err("Quá 90 phút chưa nén xong".to_string());
        }
        tokio::time::sleep(poll).await;
        let st = attach_remote_bearer(client.get(format!("{base}/selorson/ktx2/{job_id}/status")).timeout(Duration::from_secs(20)), tok)?
            .send()
            .await
            .map_err(|e| format!("Hỏi trạng thái nén lỗi: {e}"))?;
        if !st.status().is_success() {
            return Err(format!("Trạm mây trả HTTP {} khi hỏi trạng thái nén", st.status().as_u16()));
        }
        let sv: Value = st.json().await.unwrap_or(Value::Null);
        match sv.get("status").and_then(Value::as_str).unwrap_or("") {
            "succeeded" => break,
            "failed" => {
                return Err(format!("Nén KTX2 trên mây lỗi: {}", sv.get("error").and_then(Value::as_str).unwrap_or("")));
            }
            s => on_status(format!("Đang nén trên mây ({s})…")),
        }
    }

    let dl = attach_remote_bearer(client.get(format!("{base}/selorson/ktx2/{job_id}/download")), tok)?
        .send()
        .await
        .map_err(|e| format!("Tải bản nén về lỗi: {e}"))?;
    if !dl.status().is_success() {
        return Err(format!("Tải bản nén về lỗi HTTP {}", dl.status().as_u16()));
    }
    let bytes = dl.bytes().await.map_err(|e| format!("Tải bản nén về lỗi: {e}"))?;
    let tmp = runtime.with_file_name(format!(".{name}.ktx2.part"));
    std::fs::write(&tmp, &bytes).map_err(|e| format!("Không ghi được bản nén: {e}"))?;
    if glb_uses_ktx2_basisu(&tmp) != Some(true) {
        let _ = std::fs::remove_file(&tmp);
        return Err("Bản tải về không phải .glb KTX2 hợp lệ — giữ nguyên bản cũ".to_string());
    }
    if !files_identical(&master, runtime) {
        let _ = std::fs::remove_file(&tmp);
        return Err("Tệp .glb đã đổi trong lúc nén (vừa dựng lại?) — giữ nguyên bản mới, anh nén lại sau".to_string());
    }
    std::fs::rename(&tmp, runtime).map_err(|e| {
        let _ = std::fs::remove_file(&tmp);
        format!("Không thay được bản chạy (tệp đang mở?): {e}")
    })?;
    Ok((before, bytes.len() as u64))
}

#[cfg(test)]
#[path = "cloud_bridge_tests.rs"]
mod integration_tests;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn estimate_matches_ledger_numbers_and_flags_unmeasured() {
        let e = estimate_cloud_cost(3, 0, "L4", false);
        assert_eq!(e.bundle_mode, "trellis2");
        assert!((e.total_min - (1.05 + 2.49 * 3.0)).abs() < 0.01);
        assert!((e.cu - round2(e.total_min / 60.0 * 2.33)).abs() < 1e-9);
        assert!(e.measured);
        let warm = estimate_cloud_cost(1, 0, "L4", true);
        assert_eq!(warm.load_min, 0.0);
        let g4 = estimate_cloud_cost(1, 0, "g4", false);
        assert!(!g4.measured && g4.note.contains("50 giây/mảnh"));
        assert!(g4.cu > estimate_cloud_cost(1, 0, "L4", false).cu);
        let a100 = estimate_cloud_cost(1, 0, "A100", false);
        assert!(!a100.measured && a100.note.contains("chưa có số đo"));
        let k = estimate_cloud_cost(0, 2, "L4", false);
        assert_eq!(k.bundle_mode, "ktx2_batch");
        assert!(!k.measured);
        assert!((k.run_min - 180.0).abs() < 0.01, "run_min={}", k.run_min);
    }

    #[test]
    fn g4_uses_measured_rate_and_trellis_time() {
        assert_eq!(gpu_rate_cu_per_hour("G4"), 12.35);
        assert_eq!(gpu_rate_cu_per_hour(" g4 "), 12.35);
        // Lượt thật 2026-12-03: 17 mảnh, ~25 phút giữ máy ≈ 5 CU; ước tính phải cùng bậc, không còn 2,2 CU như bảng cũ.
        let e = estimate_cloud_cost(17, 0, "G4", false);
        assert_eq!(e.rate_cu_h, 12.35);
        assert!((e.run_min - round2(17.0 * 50.0 / 60.0)).abs() < 0.01, "run_min={}", e.run_min);
        assert!((e.load_min - 1.05).abs() < 1e-9);
        assert!((e.cu - round2(e.total_min / 60.0 * 12.35)).abs() < 1e-9);
        assert!(e.cu > 3.0 && e.cu < 5.5, "cu={}", e.cu);
        // Nén KTX2 trên G4 dùng số đo KTX2 (T4), không dùng số đo TRELLIS.
        let k = estimate_cloud_cost(0, 2, "G4", false);
        assert!((k.run_min - 180.0).abs() < 1e-9);
    }

    #[test]
    fn shared_lock_views_other_owner_and_dead_pid() {
        let dir = std::env::temp_dir().join(format!("ak_cloud_lock_{}", Utc::now().timestamp_nanos_opt().unwrap_or(1)));
        std::fs::create_dir_all(&dir).unwrap();
        let lk = dir.join("session.lock");
        assert!(inspect_shared_lock_file(&lk).is_none());
        std::fs::write(&lk, format!(r#"{{"owner":"filmforge","pid":{},"mode":"seedvr2_film"}}"#, std::process::id())).unwrap();
        let v = inspect_shared_lock_file(&lk).unwrap();
        assert!(v.alive && v.held_by_other_app);
        std::fs::write(&lk, format!(r#"{{"owner":"akunarch","pid":{}}}"#, std::process::id())).unwrap();
        assert!(!inspect_shared_lock_file(&lk).unwrap().held_by_other_app);
        std::fs::write(&lk, r#"{"owner":"filmforge","pid":0}"#).unwrap();
        let dead = inspect_shared_lock_file(&lk).unwrap();
        assert!(!dead.alive && !dead.held_by_other_app);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn event_parsing_and_drive_url_sanitizing() {
        assert!(parse_selorson_event_line("noise").is_none());
        assert!(parse_selorson_event_line(r#"SELORSON_EVENT={"x":1}"#).is_none());
        let ev = parse_selorson_event_line(r#"SELORSON_EVENT={"step":"backoff","wait_s":120}"#).unwrap();
        assert_eq!(ev["wait_s"], 120);
        assert_eq!(
            sanitize_drive_consent_url("https://accounts.google.com/o/oauth2?x=1#frag").as_deref(),
            Some("https://accounts.google.com/o/oauth2?x=1")
        );
        assert!(sanitize_drive_consent_url("http://evil.example").is_none());
        assert!(sanitize_drive_consent_url("https://u:p@evil.example").is_none());
    }

    #[test]
    fn lane_state_budget_pause_and_pending_work() {
        let lane = CloudLaneState::default();
        assert!(!lane.has_pending_work());
        assert_eq!(lane.approve(&[3, 4, 3]), 2);
        assert!(lane.is_approved(4) && lane.has_pending_work());
        lane.retain_approved(&|id| id == 4);
        assert_eq!(lane.approved_ids(), vec![4]);
        lane.remove_approved(4);
        assert!(!lane.has_pending_work());
        lane.ktx2_begin();
        assert!(lane.has_pending_work());
        lane.ktx2_end();
        lane.ktx2_end();
        assert!(!lane.has_pending_work());

        // Có card từ 1 giờ trước @ 2,33 CU/giờ, trần 1 CU → phải tạm dừng; nâng trần thì chạy tiếp.
        *lane.meter.lock().unwrap() = CloudMeter {
            gpu_started_unix: Some(now_unix() - 3600.0),
            rate_cu_h: 2.33,
            budget_cu: 1.0,
            ..CloudMeter::default()
        };
        assert!(lane.check_budget_pause());
        let nb = lane.raise_budget(1.0);
        assert!(nb > 2.33 && !lane.check_budget_pause());
        let e0 = lane.keepalive_epoch();
        lane.approve(&[9]);
        assert!(lane.keepalive_epoch() > e0, "đẩy món mới phải hủy đồng hồ giữ máy");
    }

    #[test]
    fn conn_file_is_read_into_ram_and_wiped() {
        let dir = std::env::temp_dir().join(format!("ak_cloud_conn_{}", Utc::now().timestamp_nanos_opt().unwrap_or(2)));
        std::fs::create_dir_all(&dir).unwrap();
        let f = dir.join("conn.txt");
        let tok = "a1b2c3d4e5f6a7b8c9d0a1b2c3d4e5f6a7b8c9d0a1b2c3d4e5f6a7b8c9d0a1b2";
        std::fs::write(&f, format!("http://127.0.0.1:18188#{tok}")).unwrap();
        let ep = read_and_wipe_conn_file(&f).unwrap();
        assert!(!f.exists(), "conn.txt phải bị xóa ngay");
        assert_eq!(ep.parsed.base_url, "http://127.0.0.1:18188");
        assert!(!format!("{ep:?}").contains(tok));
        std::fs::write(&f, format!("https://x.trycloudflare.com#{tok}")).unwrap();
        assert!(read_and_wipe_conn_file(&f).is_err(), "cầu nối SSH chỉ được trả cổng loopback");
        assert!(!f.exists());
        let _ = std::fs::remove_dir_all(&dir);
    }
}
