//! Flycam 3D (Đợt 4): cầu nối khung Flycam ↔ bộ giải Python DUY NHẤT `bin/scripts/world/flycam.py`
//! (cùng lõi với đường chat MCP), ô "🎬 Tả cảnh bay" gọi AI dòng lệnh qua `ai_cli`, và xuất nháp
//! beauty.mp4 + depth.mp4 + camera.json sang một dự án FilmForge.
//!
//! Đường bay thế giới mở nằm ở `<gốc Akunarch>/world/flycam/`, dự án lẻ ở `<projects>/<slug>/flycam/` (thiết kế 5.8).

use crate::ai_cli::{AiCliManager, Settings};
use crate::db::{akunarch_install_root, akunarch_projects_root};
use crate::gpu_queue::{resolve_ffmpeg_bin, resolve_python_cuda_bin, resolve_script_path};
use crate::projects::sanitize_project_slug;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::Stdio;
use std::sync::Mutex;
use std::time::{Duration, Instant};
use tokio::io::AsyncWriteExt;

pub const PY_TIMEOUT_SECS: u64 = 180;
pub const AI_TIMEOUT_SECS: u64 = 300;
const MAX_FLYCAM_FILE: u64 = 96 * 1024 * 1024;
pub const EXPORT_SCHEMA: &str = "akunarch.flycam_export.v1";

// ---------------- phạm vi + tên tệp ----------------

/// `world` | `project:<slug>` | `project:<slug>:mechanism` (slug đúng chuẩn dự án, chống thoát thư mục).
pub fn validate_scope(scope: &str) -> Result<String, String> {
    let s = scope.trim();
    if s == "world" {
        return Ok(s.to_string());
    }
    let rest = s.strip_prefix("project:").ok_or_else(|| format!("Phạm vi lạ '{s}' (cần world | project:<slug>[:mechanism])."))?;
    let (slug, var) = match rest.split_once(':') {
        Some((a, b)) => (a, Some(b)),
        None => (rest, None),
    };
    if var.is_some() && var != Some("mechanism") {
        return Err(format!("Phạm vi lạ '{s}'."));
    }
    let clean = sanitize_project_slug(slug)?;
    if clean != slug {
        return Err(format!("Slug dự án không hợp lệ: '{slug}'."));
    }
    Ok(s.to_string())
}

pub fn validate_id(id: &str) -> Result<String, String> {
    let t = id.trim();
    if t.is_empty() || t.len() > 80 || !t.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '-' || c == '_') {
        return Err(format!("Tên tệp đường bay không hợp lệ: '{t}' (chỉ a-z, 0-9, '-', '_')."));
    }
    Ok(t.to_string())
}

pub fn flycam_dir_in(scope: &str, install_root: &Path, projects_root: &Path) -> Result<PathBuf, String> {
    let s = validate_scope(scope)?;
    if s == "world" {
        return Ok(install_root.join("world").join("flycam"));
    }
    let slug = s.trim_start_matches("project:").split(':').next().unwrap_or_default();
    Ok(projects_root.join(slug).join("flycam"))
}

pub fn flycam_dir(scope: &str) -> Result<PathBuf, String> {
    flycam_dir_in(scope, &akunarch_install_root(), &akunarch_projects_root())
}

// ---------------- gọi bộ giải Python ----------------

fn tmp_dir() -> PathBuf {
    let n = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0);
    std::env::temp_dir().join("akunarch-flycam").join(format!("{}-{n}", std::process::id()))
}

struct TmpDir(PathBuf);
impl Drop for TmpDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

/// Chạy `python flycam.py <args>`: ẩn cửa sổ, ghi sổ tiến trình con, có hạn giờ, đòi dòng `[FLYCAM_OK]`.
pub async fn run_flycam_py(args: &[String], timeout_secs: u64) -> Result<String, String> {
    let py = resolve_python_cuda_bin();
    let script = resolve_script_path("world/flycam.py");
    let mut cmd = tokio::process::Command::new(&py);
    cmd.arg(&script)
        .args(args)
        .env("PYTHONIOENCODING", "utf-8")
        .current_dir(Path::new(&script).parent().unwrap_or(Path::new(".")))
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .kill_on_drop(true);
    #[cfg(windows)]
    {
        cmd.creation_flags(crate::ai_cli::CREATE_NO_WINDOW);
    }
    let child = cmd.spawn().map_err(|e| format!("Không chạy được Python ({py}): {e}"))?;
    let _guard = crate::child_procs::track(&child);
    let out = tokio::time::timeout(Duration::from_secs(timeout_secs), child.wait_with_output())
        .await
        .map_err(|_| format!("Bộ giải Flycam quá {timeout_secs} s, đã dừng."))?
        .map_err(|e| format!("Bộ giải Flycam lỗi: {e}"))?;
    let stdout = String::from_utf8_lossy(&out.stdout).to_string();
    let stderr = String::from_utf8_lossy(&out.stderr).to_string();
    if !out.status.success() || !stdout.contains("[FLYCAM_OK]") {
        let tail: String = stderr.chars().rev().take(1500).collect::<Vec<_>>().into_iter().rev().collect();
        return Err(format!("Bộ giải Flycam báo lỗi: {}", if tail.trim().is_empty() { stdout.trim() } else { tail.trim() }));
    }
    Ok(stdout)
}

async fn py_json(mut args: Vec<String>) -> Result<Value, String> {
    let dir = TmpDir(tmp_dir());
    std::fs::create_dir_all(&dir.0).map_err(|e| e.to_string())?;
    let out = dir.0.join("out.json");
    args.push("--out".into());
    args.push(out.to_string_lossy().to_string());
    run_flycam_py(&args, PY_TIMEOUT_SECS).await?;
    let raw = std::fs::read(&out).map_err(|e| format!("Bộ giải không ghi kết quả: {e}"))?;
    serde_json::from_slice(&raw).map_err(|e| format!("Kết quả bộ giải hỏng JSON: {e}"))
}

pub async fn scene(scope: &str, brief: bool) -> Result<Value, String> {
    let s = validate_scope(scope)?;
    let mut a = vec!["scene".into(), s];
    if brief {
        a.push("--brief".into());
    }
    py_json(a).await
}

pub async fn recipes() -> Result<Value, String> {
    py_json(vec!["recipes".into()]).await
}

/// `payload` = {options: [bản đặt hàng hoặc đường bay thô], prompt?, name?, ai?}; `save` lưu vào thư mục Flycam của phạm vi.
pub async fn solve(scope: &str, payload: &Value, save: bool, id: Option<&str>, save_dir: Option<&Path>) -> Result<Value, String> {
    let s = validate_scope(scope)?;
    let dir = TmpDir(tmp_dir());
    std::fs::create_dir_all(&dir.0).map_err(|e| e.to_string())?;
    let src = dir.0.join("orders.json");
    std::fs::write(&src, serde_json::to_vec(payload).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
    let mut a = vec!["solve".into(), src.to_string_lossy().to_string(), "--scope".into(), s];
    if save {
        a.push("--save".into());
        if let Some(i) = id {
            a.push("--id".into());
            a.push(validate_id(i)?);
        }
        if let Some(d) = save_dir {
            a.push("--save-dir".into());
            a.push(d.to_string_lossy().to_string());
        }
    }
    py_json(a).await
}

pub fn list_in(dir: &Path) -> Vec<Value> {
    let mut out = Vec::new();
    let Ok(rd) = std::fs::read_dir(dir) else { return out };
    let mut files: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|e| e.path())).filter(|p| p.extension().and_then(|x| x.to_str()) == Some("json")).collect();
    files.sort();
    for f in files {
        let Ok(raw) = std::fs::read(&f) else { continue };
        let Ok(d) = serde_json::from_slice::<Value>(&raw) else { continue };
        let stem = f.file_stem().and_then(|x| x.to_str()).unwrap_or_default().to_string();
        out.push(json!({
            "id": stem,
            "name": d.get("name").and_then(Value::as_str).unwrap_or(&stem),
            "duration_sec": d.get("duration_sec"),
            "recipe": d.pointer("/recipe/id"),
            "recipe_name": d.pointer("/recipe/name_vi"),
            "prompt": d.get("prompt").and_then(Value::as_str).unwrap_or(""),
            "updated_at": d.get("updated_at"),
            "frames": d.get("frames").and_then(Value::as_array).map(Vec::len).unwrap_or(0),
            "hard_violations": d.pointer("/report/hard_violations"),
            "has_order": d.get("order").is_some(),
        }));
    }
    out
}

pub fn load_in(dir: &Path, id: &str) -> Result<Value, String> {
    let p = dir.join(format!("{}.json", validate_id(id)?));
    let meta = std::fs::metadata(&p).map_err(|_| format!("Không có đường bay '{id}'."))?;
    if meta.len() > MAX_FLYCAM_FILE {
        return Err("Tệp đường bay quá lớn.".into());
    }
    serde_json::from_slice(&std::fs::read(&p).map_err(|e| e.to_string())?).map_err(|e| format!("Tệp đường bay hỏng JSON: {e}"))
}

pub fn delete_in(dir: &Path, id: &str) -> Result<(), String> {
    let p = dir.join(format!("{}.json", validate_id(id)?));
    std::fs::remove_file(&p).map_err(|e| format!("Không xoá được '{id}': {e}"))
}

// ---------------- ô "🎬 Tả cảnh bay" ----------------

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct AiPlanRequest {
    pub scope: String,
    pub text: String,
    pub seconds: f64,
    /// "claude" | "agy" | "codex"
    pub cli: String,
    pub model: String,
    pub effort: String,
    /// phương án đang chọn (sửa bằng lời): {order, pins}
    #[serde(default)]
    pub current: Option<Value>,
    /// chỉ dùng trong test: đường dẫn CLI giả
    #[serde(default)]
    pub cli_path: Option<String>,
}

fn hard_messages(res: &Value) -> Vec<String> {
    let mut out = Vec::new();
    for (k, r) in res.get("results").and_then(Value::as_array).into_iter().flatten().enumerate() {
        if let Some(e) = r.get("error").and_then(Value::as_str) {
            out.push(format!("PA{}: {e}", k + 1));
            continue;
        }
        for v in r.get("violations").and_then(Value::as_array).into_iter().flatten() {
            if v.get("hard").and_then(Value::as_bool) == Some(true) {
                out.push(format!("PA{}: {}", k + 1, v.get("msg").and_then(Value::as_str).unwrap_or("?")));
            }
        }
    }
    out
}

fn attach_pins(options: &mut Value, current: Option<&Value>) {
    let Some(pins) = current.and_then(|c| c.get("pins")).filter(|p| p.as_array().is_some_and(|a| !a.is_empty())) else { return };
    if let Some(first) = options.get_mut("options").and_then(Value::as_array_mut).and_then(|a| a.first_mut()) {
        first["pins"] = pins.clone();
    }
}

async fn ask_ai(mgr: &AiCliManager, settings: &Settings, req: &AiPlanRequest, violations: Option<&[String]>) -> Result<(Value, String, bool), String> {
    let dir = TmpDir(tmp_dir());
    std::fs::create_dir_all(&dir.0).map_err(|e| e.to_string())?;
    let mut a = vec!["prompt".into(), "--scope".into(), validate_scope(&req.scope)?, "--text".into(), req.text.clone(), "--seconds".into(), format!("{}", req.seconds)];
    if let Some(c) = &req.current {
        let f = dir.0.join("current.json");
        std::fs::write(&f, c.to_string()).map_err(|e| e.to_string())?;
        a.push("--current".into());
        a.push(f.to_string_lossy().to_string());
    }
    if let Some(v) = violations {
        let f = dir.0.join("violations.json");
        std::fs::write(&f, serde_json::to_string(v).unwrap_or_default()).map_err(|e| e.to_string())?;
        a.push("--violations".into());
        a.push(f.to_string_lossy().to_string());
    }
    let p = py_json(a).await?;
    let system = p.get("system").and_then(Value::as_str).unwrap_or_default();
    let user = p.get("user").and_then(Value::as_str).unwrap_or_default();
    let schema = p.get("schema").map(|s| s.to_string());
    let (prov, fb, v, _text) = mgr.run_json(settings, system, user, schema.as_deref(), AI_TIMEOUT_SECS).await.map_err(|e| e.to_string())?;
    if v.get("options").and_then(Value::as_array).map(Vec::is_empty).unwrap_or(true) {
        return Err("AI trả JSON nhưng không có phương án nào (thiếu \"options\").".into());
    }
    Ok((v, prov, fb))
}

/// Câu tả -> AI trả 1–3 bản đặt hàng -> bộ giải -> còn vi phạm cứng thì hỏi lại ĐÚNG 1 lần kèm danh sách vi phạm
/// (thiết kế 8.1). `progress(giai đoạn, lời)` báo cho giao diện.
pub async fn ai_plan(mgr: &AiCliManager, req: &AiPlanRequest, progress: impl Fn(&str, &str)) -> Result<Value, String> {
    let cli = req.cli.trim().to_ascii_lowercase();
    if cli == "codex" {
        return Err(if crate::ai_cli::resolve_codex_cli().is_some() {
            "Codex CLI đã cài nhưng đợt này chưa nối (chỉ Claude và Antigravity).".into()
        } else {
            "Codex CLI chưa cài trên máy — chọn Claude hoặc Antigravity.".into()
        });
    }
    if cli != "claude" && cli != "agy" {
        return Err(format!("AI lạ '{cli}' (claude | agy | codex)."));
    }
    if req.text.trim().is_empty() {
        return Err("Anh chưa tả cảnh.".into());
    }
    if !(2.0..=120.0).contains(&req.seconds) {
        return Err("Số giây phải từ 2 đến 120.".into());
    }
    let override_path = req.cli_path.as_ref().map(PathBuf::from);
    let settings = Settings {
        ai_provider: cli.clone(),
        ai_auto_fallback: false,
        claude_cli_path: if cli == "claude" { override_path.clone() } else { None },
        claude_model: if cli == "claude" { req.model.clone() } else { String::new() },
        agy_cli_path: if cli == "agy" { override_path } else { None },
        agy_model: if cli == "agy" { req.model.clone() } else { String::new() },
        effort: Some(req.effort.clone()).filter(|e| !e.trim().is_empty()),
    };
    let t0 = Instant::now();
    progress("ai", &format!("Đang hỏi {} ({} · {})…", if cli == "agy" { "Antigravity" } else { "Claude" }, req.model, req.effort));
    let (mut opts, prov, fb) = ask_ai(mgr, &settings, req, None).await?;
    attach_pins(&mut opts, req.current.as_ref());
    let ai_s1 = t0.elapsed().as_secs_f64();
    progress("solve", "Bộ giải đang dựng các phương án…");
    let mut payload = opts.clone();
    payload["prompt"] = json!(req.text);
    payload["ai"] = json!({"cli": cli, "model": req.model, "effort": req.effort});
    let mut res = solve(&req.scope, &payload, false, None, None).await?;
    let mut asked_again = false;
    let mut first_violations = Vec::new();
    let hard = hard_messages(&res);
    if !hard.is_empty() {
        first_violations = hard.clone();
        asked_again = true;
        progress("retry", &format!("Còn {} vi phạm cứng — gửi lại AI 1 lần…", hard.len()));
        let (mut opts2, _, _) = ask_ai(mgr, &settings, req, Some(&hard)).await?;
        attach_pins(&mut opts2, req.current.as_ref());
        let mut payload2 = opts2.clone();
        payload2["prompt"] = payload["prompt"].clone();
        payload2["ai"] = payload["ai"].clone();
        let res2 = solve(&req.scope, &payload2, false, None, None).await?;
        // giữ bản ít vi phạm cứng hơn; vẫn còn thì hiện kèm vạch đỏ, không giấu
        if hard_messages(&res2).len() <= hard.len() {
            res = res2;
            opts = opts2;
        }
    }
    progress("done", "Xong.");
    Ok(json!({
        "scope": req.scope,
        "results": res.get("results").cloned().unwrap_or(json!([])),
        "options": opts.get("options").cloned().unwrap_or(json!([])),
        "ai": {"cli": cli, "provider_used": prov, "fallback": fb, "model": req.model, "effort": req.effort,
               "seconds_total": (t0.elapsed().as_secs_f64() * 10.0).round() / 10.0, "seconds_first_ai": (ai_s1 * 10.0).round() / 10.0,
               "asked_again": asked_again, "first_violations": first_violations},
    }))
}

pub async fn ai_status(mgr: &AiCliManager, force: bool) -> Value {
    let st = mgr.full_status(&Settings::default(), force).await;
    json!({
        "status": st,
        "claude_models": crate::ai_cli::claude_model_options(),
        "effort_levels": crate::ai_cli::EFFORT_LEVELS,
        "default": {"cli": "claude", "model": "sonnet", "effort": "medium"},
    })
}

// ---------------- xuất nháp ----------------

/// Danh sách dự án FilmForge (`E:\FilmForge-Projects\<id>\project.json`) để chọn nơi gửi bản nháp.
pub fn filmforge_projects_in(root: &Path) -> Vec<Value> {
    let mut out = Vec::new();
    let Ok(rd) = std::fs::read_dir(root) else { return out };
    for e in rd.flatten() {
        let pj = e.path().join("project.json");
        let Ok(raw) = std::fs::read(&pj) else { continue };
        let Ok(v) = serde_json::from_slice::<Value>(&raw) else { continue };
        let id = e.file_name().to_string_lossy().to_string();
        let name = ["name", "title"].iter().find_map(|k| v.get(*k).and_then(Value::as_str)).unwrap_or(&id).to_string();
        out.push(json!({"id": id, "name": name, "path": e.path().to_string_lossy()}));
    }
    out.sort_by(|a, b| a["name"].as_str().cmp(&b["name"].as_str()));
    out
}

pub fn filmforge_root() -> PathBuf {
    std::env::var("AKUNARCH_FILMFORGE_PROJECTS").ok().filter(|v| !v.trim().is_empty()).map(PathBuf::from).unwrap_or_else(|| PathBuf::from(r"E:\FilmForge-Projects"))
}

#[derive(Debug, Clone, Deserialize)]
pub struct ExportBegin {
    pub scope: String,
    pub id: String,
    pub width: u32,
    pub height: u32,
    pub fps: u32,
    pub frames: u32,
}

struct ExportSession {
    dir: PathBuf,
    req: ExportBegin,
    beauty: Pipe,
    depth: Pipe,
    pushed: HashMap<String, u32>,
    started: Instant,
}

/// Ống ffmpeg: `stdin` được lấy ra ghi NGOÀI khoá (await) rồi trả lại; `None` = đang có lô khác ghi.
struct Pipe {
    child: tokio::process::Child,
    stdin: Option<tokio::process::ChildStdin>,
}

static EXPORTS: Mutex<Option<HashMap<String, ExportSession>>> = Mutex::new(None);

fn spawn_ffmpeg(w: u32, h: u32, fps: u32, out: &Path, gray: bool) -> Result<Pipe, String> {
    let mut cmd = tokio::process::Command::new(resolve_ffmpeg_bin());
    // khung đọc từ render target WebGL là từ DƯỚI lên -> vflip; depth lấy kênh R làm xám
    let vf = if gray { "vflip,format=gray" } else { "vflip,format=yuv420p" };
    cmd.args(["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", &format!("{w}x{h}"), "-r", &fps.to_string(), "-i", "-", "-vf", vf])
        .args(["-c:v", "libx264", "-crf", "16", "-pix_fmt", if gray { "gray" } else { "yuv420p" }, "-movflags", "+faststart"])
        .arg(out)
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .kill_on_drop(true);
    #[cfg(windows)]
    {
        cmd.creation_flags(crate::ai_cli::CREATE_NO_WINDOW);
    }
    let mut child = cmd.spawn().map_err(|e| format!("Không chạy được ffmpeg: {e}"))?;
    let stdin = child.stdin.take().ok_or("ffmpeg không mở được ống nhập")?;
    Ok(Pipe { child, stdin: Some(stdin) })
}

pub fn export_dir_for(scope: &str, id: &str) -> Result<PathBuf, String> {
    Ok(flycam_dir(scope)?.join("drafts").join(validate_id(id)?))
}

pub fn export_begin_in(req: ExportBegin, dir: PathBuf) -> Result<String, String> {
    validate_scope(&req.scope)?;
    validate_id(&req.id)?;
    if req.width == 0 || req.height == 0 || req.width > 4096 || req.height > 4096 || req.fps == 0 || req.fps > 120 || req.frames == 0 || req.frames > 120 * 120 {
        return Err("Thông số xuất nháp không hợp lệ.".into());
    }
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let beauty = spawn_ffmpeg(req.width, req.height, req.fps, &dir.join("beauty.mp4"), false)?;
    let depth = spawn_ffmpeg(req.width, req.height, req.fps, &dir.join("depth.mp4"), true)?;
    let sid = format!("{}-{}", req.id, std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0));
    let mut g = EXPORTS.lock().map_err(|_| "khoá xuất nháp hỏng")?;
    g.get_or_insert_with(HashMap::new).insert(
        sid.clone(),
        ExportSession { dir, req, beauty, depth, pushed: HashMap::new(), started: Instant::now() },
    );
    Ok(sid)
}

/// Nhận 1 lô khung RGBA thô (nhiều khung nối liền) cho `kind` = beauty | depth, ghi thẳng vào ống ffmpeg.
pub async fn export_push(sid: &str, kind: &str, bytes: &[u8]) -> Result<u32, String> {
    if kind != "beauty" && kind != "depth" {
        return Err(format!("Loại khung lạ '{kind}'."));
    }
    let (mut stdin, frame_bytes) = {
        let mut g = EXPORTS.lock().map_err(|_| "khoá xuất nháp hỏng")?;
        let s = g.as_mut().and_then(|m| m.get_mut(sid)).ok_or("Phiên xuất nháp không còn.")?;
        let fb = (s.req.width * s.req.height * 4) as usize;
        let pipe = if kind == "beauty" { &mut s.beauty } else { &mut s.depth };
        (pipe.stdin.take().ok_or("Ống ffmpeg đang nhận lô khác.")?, fb)
    };
    let res = if frame_bytes == 0 || bytes.len() % frame_bytes != 0 {
        Err(format!("Lô khung lệch cỡ ({} byte, mỗi khung {frame_bytes}).", bytes.len()))
    } else {
        stdin.write_all(bytes).await.map_err(|e| format!("ffmpeg ngừng nhận khung: {e}"))
    };
    let mut g = EXPORTS.lock().map_err(|_| "khoá xuất nháp hỏng")?;
    let s = g.as_mut().and_then(|m| m.get_mut(sid)).ok_or("Phiên xuất nháp không còn.")?;
    if kind == "beauty" { s.beauty.stdin = Some(stdin) } else { s.depth.stdin = Some(stdin) }
    res?;
    let c = s.pushed.entry(kind.to_string()).or_insert(0);
    *c += (bytes.len() / frame_bytes) as u32;
    Ok(*c)
}

pub fn ffprobe_frames(ffmpeg: &str, mp4: &Path) -> Option<u64> {
    let probe = Path::new(ffmpeg).with_file_name(if cfg!(windows) { "ffprobe.exe" } else { "ffprobe" });
    let bin = if probe.is_file() { probe.to_string_lossy().to_string() } else { "ffprobe".to_string() };
    let mut cmd = std::process::Command::new(bin);
    cmd.args(["-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0"]).arg(mp4);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(crate::ai_cli::CREATE_NO_WINDOW);
    }
    let out = cmd.output().ok()?;
    String::from_utf8_lossy(&out.stdout).trim().parse().ok()
}

/// Đóng ống, chờ ffmpeg, đếm khung bằng ffprobe, ghi camera.json; nếu chọn dự án FilmForge thì chép bộ
/// sang `<dự án>/source/akunarch/<id>/`.
pub async fn export_finish(sid: &str, camera: Value, filmforge_project: Option<&str>, ff_root: &Path) -> Result<Value, String> {
    let mut s = {
        let mut g = EXPORTS.lock().map_err(|_| "khoá xuất nháp hỏng")?;
        g.as_mut().and_then(|m| m.remove(sid)).ok_or("Phiên xuất nháp không còn.")?
    };
    let mut errs = Vec::new();
    for (name, pipe) in [("beauty", &mut s.beauty), ("depth", &mut s.depth)] {
        if let Some(mut stdin) = pipe.stdin.take() {
            let _ = stdin.shutdown().await;
        }
        match tokio::time::timeout(Duration::from_secs(120), pipe.child.wait()).await {
            Ok(Ok(st)) if st.success() => {}
            Ok(Ok(st)) => errs.push(format!("ffmpeg {name} thoát mã {st}")),
            Ok(Err(e)) => errs.push(format!("ffmpeg {name}: {e}")),
            Err(_) => errs.push(format!("ffmpeg {name} quá 120 s")),
        }
    }
    if !errs.is_empty() {
        return Err(errs.join("; "));
    }
    let ff = resolve_ffmpeg_bin();
    let nb = ffprobe_frames(&ff, &s.dir.join("beauty.mp4"));
    let nd = ffprobe_frames(&ff, &s.dir.join("depth.mp4"));
    let mut cam = camera;
    cam["schema"] = json!(EXPORT_SCHEMA);
    cam["flycam_id"] = json!(s.req.id);
    cam["scope"] = json!(s.req.scope);
    cam.as_object_mut().map(|o| o.entry("variant").or_insert(json!("draft")));
    cam["fps"] = json!(s.req.fps);
    cam["width"] = json!(s.req.width);
    cam["height"] = json!(s.req.height);
    cam["frames"] = json!(s.req.frames);
    cam["duration_sec"] = json!(s.req.frames as f64 / s.req.fps as f64);
    cam["beauty"] = json!("beauty.mp4");
    cam["depth"] = json!("depth.mp4");
    cam["created_at"] = json!(chrono::Local::now().to_rfc3339());
    std::fs::write(s.dir.join("camera.json"), serde_json::to_vec_pretty(&cam).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
    let mut copied = None;
    if let Some(pid) = filmforge_project.filter(|p| !p.trim().is_empty()) {
        let proj = ff_root.join(pid);
        if pid.contains(['/', '\\']) || pid.contains("..") || !proj.join("project.json").is_file() {
            return Err(format!("Không thấy dự án FilmForge '{pid}'."));
        }
        let dst = proj.join("source").join("akunarch").join(&s.req.id);
        std::fs::create_dir_all(&dst).map_err(|e| e.to_string())?;
        for f in ["beauty.mp4", "depth.mp4", "camera.json"] {
            std::fs::copy(s.dir.join(f), dst.join(f)).map_err(|e| format!("Không chép {f}: {e}"))?;
        }
        copied = Some(dst.to_string_lossy().to_string());
    }
    Ok(json!({
        "dir": s.dir.to_string_lossy(),
        "frames_expected": s.req.frames,
        "beauty_frames": nb,
        "depth_frames": nd,
        "seconds": (s.started.elapsed().as_secs_f64() * 10.0).round() / 10.0,
        "filmforge_dir": copied,
    }))
}

pub fn export_cancel(sid: &str) {
    if let Ok(mut g) = EXPORTS.lock() {
        if let Some(m) = g.as_mut() {
            m.remove(sid); // kill_on_drop dừng ffmpeg
        }
    }
}

#[cfg(test)]
#[path = "flycam_tests.rs"]
mod tests;
