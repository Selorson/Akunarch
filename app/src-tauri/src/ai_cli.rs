// shortcut: bản chép FilmForge ai_cli.rs, sửa lỗi phải sửa 2 nơi; tách thư viện chung khi có app thứ 3 cần
//! Gọi AI dòng lệnh cho ô "🎬 Tả cảnh bay" (Flycam) — chép gọn từ FilmForge `ai_cli.rs` (dò cài đặt / đăng nhập,
//! chạy `claude` + `agy`, phân loại lỗi), thêm `--effort`, `--json-schema` cho AGY và dò Codex (chưa cài thì báo).
//!
//! TUÂN THỦ CHÍNH SÁCH TUYỆT ĐỐI:
//! - Chỉ gọi tệp thực thi CLI công khai chính thức (`claude`, `agy`, sau này `codex`) đã cài trên máy người dùng
//!   và sử dụng phiên đăng nhập chính chủ do chính người dùng tự thực hiện trên Terminal.
//! - TUYỆT ĐỐI KHÔNG đọc, giải mã, sao chép hay trích xuất `.credentials.json`, OAuth token,
//!   macOS Keychain hay Windows Credential Manager; không giả mạo header hay gọi thẳng endpoint nội bộ;
//!   không tự đăng nhập thay người dùng.

use std::collections::HashSet;
use std::path::{Path, PathBuf};
use std::process::Stdio;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use serde_json::Value;
use tokio::io::{AsyncReadExt, AsyncWriteExt};

static RUN_SEQ: AtomicU64 = AtomicU64::new(0);

#[cfg(windows)]
pub const CREATE_NO_WINDOW: u32 = 0x0800_0000;

/// Lỗi gọn của bản chép (FilmForge dùng `crate::error::AppError`).
#[derive(Debug)]
pub struct AppError(String);
impl AppError {
  pub fn msg(m: impl Into<String>) -> Self {
    AppError(m.into())
  }
}
impl std::fmt::Display for AppError {
  fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
    f.write_str(&self.0)
  }
}
impl From<std::io::Error> for AppError {
  fn from(e: std::io::Error) -> Self {
    AppError(format!("Lỗi đọc/ghi tệp: {e}"))
  }
}
impl From<serde_json::Error> for AppError {
  fn from(e: serde_json::Error) -> Self {
    AppError(format!("Lỗi dữ liệu JSON: {e}"))
  }
}
pub type AppResult<T> = Result<T, AppError>;

/// Lựa chọn AI của 1 lượt (FilmForge đọc từ Settings; Akunarch nhận thẳng từ ô chọn trong khung Flycam).
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct Settings {
  pub ai_provider: String,
  pub ai_auto_fallback: bool,
  pub claude_cli_path: Option<PathBuf>,
  pub claude_model: String,
  pub agy_cli_path: Option<PathBuf>,
  pub agy_model: String,
  /// none|low|medium|high|xhigh|max (cả `claude` và `agy` đều có cờ `--effort`)
  pub effort: Option<String>,
}

pub const MIN_AGY_VERSION: (u64, u64, u64) = (1, 1, 8);
pub const MAX_AGY_PROMPT_UTF16: usize = 24_000;
pub const MAX_AGY_BATCH_PROMPT_UTF16: usize = 7_000;
pub const AGY_PRINT_TIMEOUT_MARGIN_SECS: u64 = 30;
pub const DEFAULT_AI_TIMEOUT_SECS: u64 = 240;
pub const PROBE_CACHE_TTL_SECS: u64 = 60;
pub const CLAUDE_REMOVED_ENV_VARS: &[&str] = &[
  "ANTHROPIC_API_KEY",
  "ANTHROPIC_AUTH_TOKEN",
  "CLAUDECODE",
  "CLAUDE_CODE_ENTRYPOINT",
];

// ---------- Kiểu dữ liệu giao tiếp với Giao diện ----------

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct AiModelOption {
  pub value: String,
  pub label: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ClaudeCliStatus {
  pub installed: bool,
  pub path: Option<String>,
  pub source: Option<String>,
  pub version: Option<String>,
  pub logged_in: bool,
  pub email: Option<String>,
  pub subscription: Option<String>,
  pub auth_hint: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AgyCliStatus {
  pub installed: bool,
  pub path: Option<String>,
  pub source: Option<String>,
  pub version: Option<String>,
  pub version_supported: bool,
  /// `"ready"` | `"required"` | `"unknown"`
  pub auth_state: String,
  pub logged_in: bool,
  pub models: Vec<AiModelOption>,
  pub auth_hint: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AiProvidersStatus {
  pub claude: ClaudeCliStatus,
  pub agy: AgyCliStatus,
  pub codex: CodexCliStatus,
  pub busy: bool,
}

/// Codex CLI: đợt này chỉ dò có cài hay chưa (máy anh 2026-12-10 chưa cài) — chưa cài thì ô chọn mờ "chưa cài".
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct CodexCliStatus {
  pub installed: bool,
  pub path: Option<String>,
}

pub fn resolve_codex_cli() -> Option<PathBuf> {
  if let Ok(v) = std::env::var("AKUNARCH_CODEX_CLI") {
    let p = PathBuf::from(v.trim());
    if !v.trim().is_empty() && p.is_file() {
      return Some(p);
    }
  }
  find_in_path(&["codex.exe", "codex.cmd", "codex"])
}

pub const EFFORT_LEVELS: &[&str] = &["none", "low", "medium", "high", "xhigh", "max"];

/// Thêm `--effort <mức>` (cả `claude` và `agy` đều có cờ này); mức lạ thì báo lỗi, không đoán.
pub fn push_effort(args: &mut Vec<String>, effort: Option<&str>) -> AppResult<()> {
  if let Some(e) = effort.map(str::trim).filter(|x| !x.is_empty()) {
    if !EFFORT_LEVELS.contains(&e) {
      return Err(AppError::msg(format!("Mức suy nghĩ '{e}' không hợp lệ (none|low|medium|high|xhigh|max)")));
    }
    args.push("--effort".to_string());
    args.push(e.to_string());
  }
  Ok(())
}

/// Bí danh model Claude CLI cho ô chọn (CLI tự trỏ tới bản mới nhất của từng họ).
pub fn claude_model_options() -> Vec<AiModelOption> {
  [("sonnet", "Sonnet (vừa, nhanh)"), ("opus", "Opus (mạnh nhất)"), ("haiku", "Haiku (nhẹ, rẻ)")]
    .iter()
    .map(|(v, l)| AiModelOption { value: v.to_string(), label: l.to_string() })
    .collect()
}

/// Bỏ đường dẫn máy chủ + che khoá kiểu `Bearer …`/chuỗi hex dài khỏi lời báo lỗi (gọn từ FilmForge error.rs).
pub fn strip_raw_urls(input: &str) -> String {
  let mut out = String::with_capacity(input.len());
  let mut rest = input;
  loop {
    let idx = match (rest.find("http://"), rest.find("https://")) {
      (Some(a), Some(b)) => a.min(b),
      (Some(a), None) | (None, Some(a)) => a,
      (None, None) => break,
    };
    out.push_str(&rest[..idx]);
    let after = &rest[idx..];
    let end = after
      .find(|c: char| c.is_whitespace() || matches!(c, ')' | ']' | '>' | '"' | '\'' | ',' | ';'))
      .unwrap_or(after.len());
    out.push_str("[máy chủ]");
    rest = &after[end..];
  }
  out.push_str(rest);
  out
    .split(' ')
    .map(|w| {
      let hexish = w.len() >= 32 && w.chars().all(|c| c.is_ascii_hexdigit() || c == '-');
      if hexish { "[ẩn khóa]".to_string() } else { w.to_string() }
    })
    .collect::<Vec<_>>()
    .join(" ")
    .replace("Bearer ", "Bearer [ẩn khóa] ")
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AiConnectionTestResult {
  pub ok: bool,
  pub provider_used: String,
  pub fallback_used: bool,
  pub latency_ms: u64,
  pub message: String,
  pub status: AiProvidersStatus,
}

#[derive(Debug, Clone)]
struct CliRunSuccess {
  pub text: String,
  pub structured: Option<Value>,
}

#[derive(Debug, Clone)]
struct CliRunFailure {
  pub code: String,
  pub message: String,
}

// ---------- Các hàm thuần (kiểm thử đơn vị độc lập 100%) ----------

pub fn parse_version_tuple(text: &str) -> Option<(u64, u64, u64)> {
  for token in text.split(|ch: char| !(ch.is_ascii_digit() || ch == '.')) {
    let parts: Vec<&str> = token.split('.').collect();
    if parts.len() < 3 {
      continue;
    }
    let (Ok(major), Ok(minor), Ok(patch)) =
      (parts[0].parse(), parts[1].parse(), parts[2].parse())
    else {
      continue;
    };
    return Some((major, minor, patch));
  }
  None
}

pub fn pick_highest_version_dir(dirs: &[String]) -> Option<String> {
  dirs
    .iter()
    .filter_map(|d| parse_version_tuple(d).map(|v| (v, d)))
    .max_by_key(|(v, _)| *v)
    .map(|(_, d)| d.clone())
}

pub fn validate_claude_model(model: &str) -> AppResult<()> {
  let trimmed = model.trim();
  if trimmed.is_empty() {
    return Ok(());
  }
  if trimmed.len() > 80
    || !trimmed
      .chars()
      .all(|c| c.is_ascii_alphanumeric() || "-._[]".contains(c))
  {
    return Err(AppError::msg(
      "Tên model Claude CLI không hợp lệ (ví dụ hợp lệ: sonnet, opus, haiku, claude-sonnet-4-6)",
    ));
  }
  Ok(())
}

pub fn validate_agy_model(model: &str) -> AppResult<()> {
  let trimmed = model.trim();
  if trimmed.is_empty() {
    return Ok(());
  }
  if trimmed.len() > 120
    || trimmed
      .chars()
      .any(|ch| ch.is_control() || "\"'`$;&|<>\n\r".contains(ch))
  {
    return Err(AppError::msg(
      "Tên model AGY CLI chứa ký tự không hợp lệ — hãy chọn từ danh sách `agy models`",
    ));
  }
  Ok(())
}

/// Cắt an toàn chuỗi theo trần đơn vị UTF-16 (`<= 24.000`), luôn dừng đúng ranh giới ký tự Unicode
/// để không bao giờ làm vỡ dấu tiếng Việt hay cặp surrogate.
pub fn truncate_utf16_safe(text: &str, max_units: usize) -> String {
  let mut used = 0usize;
  let mut out = String::new();
  for ch in text.chars() {
    let w = ch.len_utf16();
    if used + w > max_units {
      break;
    }
    used += w;
    out.push(ch);
  }
  out
}

pub fn strip_ansi_codes(s: &str) -> String {
  let mut out = String::with_capacity(s.len());
  let mut chars = s.chars().peekable();
  while let Some(c) = chars.next() {
    if c == '\u{1b}' {
      if chars.peek() == Some(&'[') {
        chars.next();
        for c2 in chars.by_ref() {
          if c2.is_ascii_alphabetic() {
            break;
          }
        }
      }
      continue;
    }
    out.push(c);
  }
  out
}

pub fn parse_agy_models_output(stdout: &str) -> Vec<AiModelOption> {
  let clean = strip_ansi_codes(stdout);
  let mut out: Vec<AiModelOption> = Vec::new();
  for line in clean.lines() {
    let (value, label) = match line.split_once('\t') {
      Some((id, name)) => (id.trim().to_string(), name.trim().to_string()),
      None => {
        let name = line
          .trim()
          .trim_start_matches(|c: char| {
            c.is_ascii_digit() || "-*•>❯✔✓○●[]().".contains(c) || c.is_whitespace()
          })
          .split("  ")
          .next()
          .unwrap_or("")
          .trim()
          .to_string();
        if !(name.starts_with("Gemini")
          || name.starts_with("Claude")
          || name.starts_with("GPT")
          || name.starts_with("Nano"))
        {
          continue;
        }
        (name.clone(), name)
      }
    };
    if value.len() < 3 || value.len() > 120 || label.is_empty() || label.len() > 120 {
      continue;
    }
    if validate_agy_model(&value).is_err() {
      continue;
    }
    if out.iter().any(|m| m.value.eq_ignore_ascii_case(&value)) {
      continue;
    }
    out.push(AiModelOption { value, label });
  }
  out
}

/// Dựng danh sách tham số cô lập hoàn toàn cho 1 lượt Claude CLI (chỉ xử lý văn bản, tắt toàn bộ tool đọc/ghi máy).
pub fn build_claude_args(
  system_prompt: &str,
  model: Option<&str>,
  json_schema: Option<&str>,
) -> AppResult<Vec<String>> {
  let mut args = vec![
    "-p".to_string(),
    "--output-format".to_string(),
    "json".to_string(),
    "--setting-sources".to_string(),
    "".to_string(),
    "--strict-mcp-config".to_string(),
    "--disable-slash-commands".to_string(),
    "--no-session-persistence".to_string(),
    "--exclude-dynamic-system-prompt-sections".to_string(),
    "--tools".to_string(),
    "".to_string(),
    "--system-prompt".to_string(),
    system_prompt.to_string(),
  ];
  if let Some(m) = model.map(str::trim).filter(|s| !s.is_empty()) {
    validate_claude_model(m)?;
    args.push("--model".to_string());
    args.push(m.to_string());
  }
  if let Some(schema) = json_schema.map(str::trim).filter(|s| !s.is_empty()) {
    args.push("--json-schema".to_string());
    args.push(schema.to_string());
  }
  Ok(args)
}

/// Dựng danh sách tham số `argv` cho AGY CLI (`--print <prompt> --output-format stream-json --print-timeout <timeout-30>s`).
pub fn build_agy_args(
  prompt: &str,
  timeout_secs: u64,
  model: Option<&str>,
) -> AppResult<Vec<String>> {
  let safe_prompt = truncate_utf16_safe(prompt, MAX_AGY_PROMPT_UTF16);
  if safe_prompt.trim().is_empty() {
    return Err(AppError::msg("Prompt gửi AGY CLI không được để trống"));
  }
  let effective_timeout = timeout_secs.max(60);
  let print_timeout = effective_timeout
    .saturating_sub(AGY_PRINT_TIMEOUT_MARGIN_SECS)
    .max(30);
  let mut args = vec![
    "--print".to_string(),
    safe_prompt,
    "--output-format".to_string(),
    "stream-json".to_string(),
    "--print-timeout".to_string(),
    format!("{print_timeout}s"),
  ];
  if let Some(m) = model.map(str::trim).filter(|s| !s.is_empty()) {
    validate_agy_model(m)?;
    args.push("--model".to_string());
    args.push(m.to_string());
  }
  Ok(args)
}

pub fn is_quota_error_code(code: &str) -> bool {
  matches!(code, "QUOTA_LIMIT" | "QUOTA_EXHAUSTED")
}

pub fn classify_claude_error(result_obj: Option<&Value>, detail: &str) -> &'static str {
  if let Some(obj) = result_obj {
    if obj
      .pointer("/rate_limit_info/status")
      .and_then(Value::as_str)
      == Some("rejected")
    {
      return "QUOTA_LIMIT";
    }
  }
  let lower = detail.to_lowercase();
  if [
    "/login",
    "not logged in",
    "not signed in",
    "please run `claude",
    "authentication",
    "unauthorized",
    "invalid api key",
  ]
  .iter()
  .any(|k| lower.contains(k))
  {
    "AUTH_REQUIRED"
  } else if [
    "usage limit",
    "limit reached",
    "rate limit",
    "hit your limit",
    "quota",
    "insufficient_quota",
    "resource_exhausted",
    "credits exhausted",
  ]
  .iter()
  .any(|k| lower.contains(k))
  {
    "QUOTA_LIMIT"
  } else {
    "RUN_FAILED"
  }
}

pub fn classify_agy_error(detail: &str) -> &'static str {
  let lower = detail.to_lowercase();
  if [
    "not signed in",
    "not logged in",
    "please sign in",
    "please log in",
    "authentication required",
    "unauthorized",
  ]
  .iter()
  .any(|k| lower.contains(k))
  {
    "AUTH_REQUIRED"
  } else if [
    "quota",
    "rate limit",
    "resource exhausted",
    "resource_exhausted",
    "credits exhausted",
    "usage limit",
  ]
  .iter()
  .any(|k| lower.contains(k))
  {
    "QUOTA_EXHAUSTED"
  } else {
    "RUN_FAILED"
  }
}

/// Rút cấu trúc JSON từ chuỗi văn bản của mô hình (hỗ trợ JSON trần, khối ```json ... ``` hoặc cặp ngoặc `{...}`).
pub fn extract_json_value_from_text(text: &str) -> Option<Value> {
  let trimmed = text.trim();
  if trimmed.is_empty() {
    return None;
  }
  if let Ok(v) = serde_json::from_str::<Value>(trimmed) {
    if v.is_object() || v.is_array() {
      return Some(v);
    }
  }

  // Thử bóc khối ```json ... ``` hoặc ``` ... ```
  if let Some(fence_start) = trimmed.find("```") {
    let after_ticks = &trimmed[fence_start + 3..];
    if let Some(nl_pos) = after_ticks.find('\n') {
      let body = &after_ticks[nl_pos + 1..];
      if let Some(end_ticks) = body.find("```") {
        let candidate = body[..end_ticks].trim();
        if let Ok(v) = serde_json::from_str::<Value>(candidate) {
          if v.is_object() || v.is_array() {
            return Some(v);
          }
        }
      }
    }
  }

  // Quét lần lượt từng vị trí mở ngoặc `{` bằng bộ giải mã luồng để không bị kẹt bởi `{s1}` trong câu dẫn trước JSON
  for (idx, _) in trimmed.match_indices('{') {
    let mut stream = serde_json::Deserializer::from_str(&trimmed[idx..]).into_iter::<Value>();
    if let Some(Ok(v)) = stream.next() {
      if v.is_object() {
        return Some(v);
      }
    }
  }
  None
}

/// Phân tích đầu ra `--output-format json` của Claude CLI.
pub fn parse_claude_output(
  stdout: &str,
  stderr: &str,
  exit_ok: bool,
) -> Result<(String, Option<Value>), (String, String)> {
  let trimmed = stdout.trim();
  let mut result_obj: Option<Value> = None;

  if !trimmed.is_empty() {
    if let Ok(parsed) = serde_json::from_str::<Value>(trimmed) {
      match parsed {
        Value::Object(_) => {
          result_obj = Some(parsed);
        }
        Value::Array(items) => {
          result_obj = items
            .iter()
            .rev()
            .find(|v| v.get("type").and_then(Value::as_str) == Some("result"))
            .cloned()
            .or_else(|| items.into_iter().next_back());
        }
        _ => {}
      }
    } else {
      for line in trimmed.lines().rev() {
        let l = line.trim();
        if l.is_empty() {
          continue;
        }
        if let Ok(v) = serde_json::from_str::<Value>(l) {
          if v.get("type").and_then(Value::as_str) == Some("result") || result_obj.is_none() {
            result_obj = Some(v.clone());
            if v.get("type").and_then(Value::as_str) == Some("result") {
              break;
            }
          }
        }
      }
    }
  }

  if let Some(ref obj) = result_obj {
    let is_error = obj
      .get("is_error")
      .and_then(Value::as_bool)
      .unwrap_or(false);
    let text = obj
      .get("result")
      .and_then(Value::as_str)
      .unwrap_or("")
      .trim()
      .to_string();
    let structured = obj
      .get("structured_output")
      .cloned()
      .filter(|v| !v.is_null())
      .or_else(|| extract_json_value_from_text(&text));

    if !is_error && (structured.is_some() || !text.is_empty()) {
      return Ok((text, structured));
    }

    let detail = if !text.is_empty() {
      text
    } else if !stderr.trim().is_empty() {
      stderr.trim().to_string()
    } else {
      trimmed.chars().take(500).collect()
    };
    let code = classify_claude_error(Some(obj), &detail).to_string();
    return Err((code, detail));
  }

  if exit_ok && !trimmed.is_empty() {
    let structured = extract_json_value_from_text(trimmed);
    return Ok((trimmed.to_string(), structured));
  }

  let detail = if !stderr.trim().is_empty() {
    stderr.trim().to_string()
  } else if !trimmed.is_empty() {
    trimmed.chars().take(500).collect()
  } else {
    "Claude CLI kết thúc mà không trả về nội dung.".to_string()
  };
  let code = classify_claude_error(None, &detail).to_string();
  Err((code, detail))
}

fn extract_agy_value_text(value: &Value) -> Option<String> {
  match value {
    Value::String(s) if !s.trim().is_empty() => Some(s.clone()),
    Value::Array(items) => {
      let parts: Vec<String> = items.iter().filter_map(extract_agy_value_text).collect();
      (!parts.is_empty()).then(|| parts.join("\n"))
    }
    Value::Object(map) => {
      for key in [
        "response", "result", "text", "content", "output", "message", "error",
      ] {
        if let Some(t) = map.get(key).and_then(extract_agy_value_text) {
          return Some(t);
        }
      }
      None
    }
    _ => None,
  }
}

/// Phân tích đầu ra `--output-format stream-json` của AGY CLI.
pub fn parse_agy_stream_output(
  stdout: &str,
  stderr: &str,
  exit_ok: bool,
) -> Result<(String, Option<Value>), (String, String)> {
  let mut delta_buf = String::new();
  let mut final_result_text: Option<String> = None;
  let mut last_non_status_text: Option<String> = None;
  let mut denied_tools: Vec<String> = Vec::new();
  let mut explicit_error: Option<String> = None;

  for raw_line in stdout.lines() {
    let trimmed = raw_line.trim();
    if trimmed.is_empty() {
      continue;
    }
    match serde_json::from_str::<Value>(trimmed) {
      Ok(payload) => {
        let kind = payload
          .get("type")
          .or_else(|| payload.get("event"))
          .and_then(Value::as_str)
          .unwrap_or("output");

        if let Some(delta) = payload
          .get("step_update")
          .and_then(|su| su.get("text_delta"))
          .and_then(Value::as_str)
        {
          delta_buf.push_str(delta);
          continue;
        }

        if kind == "error" {
          if let Some(err_txt) = extract_agy_value_text(&payload) {
            explicit_error = Some(err_txt);
          }
          continue;
        }

        if kind == "result" {
          if let Some(denied) = payload
            .get("result")
            .and_then(|r| r.get("denied_actions"))
            .and_then(Value::as_array)
          {
            for item in denied {
              if let Some(name) = item
                .get("display_name")
                .or_else(|| item.get("action"))
                .and_then(Value::as_str)
              {
                denied_tools.push(name.to_string());
              }
            }
          }
          let status_str = payload
            .get("result")
            .and_then(|r| r.get("status"))
            .and_then(Value::as_str)
            .unwrap_or("");
          if status_str.eq_ignore_ascii_case("FAILED") || status_str.eq_ignore_ascii_case("ERROR") {
            if let Some(err_txt) = extract_agy_value_text(&payload) {
              explicit_error = Some(err_txt);
            }
          } else if let Some(txt) = payload
            .get("result")
            .and_then(|r| {
              if r.is_string() {
                r.as_str().map(str::to_string)
              } else {
                r.get("response")
                  .or_else(|| r.get("text"))
                  .or_else(|| r.get("output"))
                  .and_then(extract_agy_value_text)
              }
            })
            .or_else(|| payload.get("response").and_then(extract_agy_value_text))
          {
            if !txt.trim().is_empty() {
              final_result_text = Some(txt);
            }
          }
          continue;
        }

        if !matches!(kind, "init" | "step_update" | "status") {
          if let Some(txt) = extract_agy_value_text(&payload) {
            if !txt.trim().is_empty() {
              last_non_status_text = Some(txt);
            }
          }
        }
      }
      Err(_) => {
        last_non_status_text = Some(trimmed.to_string());
      }
    }
  }

  let best_text = final_result_text
    .or_else(|| (!delta_buf.trim().is_empty()).then(|| delta_buf.trim().to_string()))
    .or(last_non_status_text)
    .unwrap_or_default();

  if exit_ok && explicit_error.is_none() && !best_text.trim().is_empty() {
    let structured = extract_json_value_from_text(&best_text);
    return Ok((best_text.trim().to_string(), structured));
  }

  if exit_ok && best_text.trim().is_empty() && !denied_tools.is_empty() {
    return Err((
      "PERMISSION_DENIED".to_string(),
      format!(
        "AGY CLI yêu cầu quyền công cụ ({}) trong chế độ chạy nền.",
        denied_tools.join(", ")
      ),
    ));
  }

  let detail = explicit_error
    .or_else(|| (!stderr.trim().is_empty()).then(|| stderr.trim().to_string()))
    .or_else(|| (!best_text.trim().is_empty()).then(|| best_text.trim().to_string()))
    .unwrap_or_else(|| "AGY CLI kết thúc nhưng không trả về nội dung.".to_string());
  let code = classify_agy_error(&detail).to_string();
  Err((code, detail))
}

// ---------- Dò tìm tệp thực thi công khai trên máy ----------

fn find_in_path(candidates: &[&str]) -> Option<PathBuf> {
  let path_var = std::env::var_os("PATH")?;
  // Ưu tiên thứ tự ứng viên (.exe trước .cmd) trên toàn bộ PATH để gọi trực tiếp binary gốc nếu có
  let dirs: Vec<PathBuf> = std::env::split_paths(&path_var).collect();
  for name in candidates {
    for dir in &dirs {
      let full = dir.join(name);
      if full.is_file() {
        return Some(full);
      }
    }
  }
  None
}

fn find_claude_standalone() -> Option<PathBuf> {
  let home = std::env::var_os(if cfg!(windows) { "USERPROFILE" } else { "HOME" })?;
  let bin_name = if cfg!(windows) { "claude.exe" } else { "claude" };
  let p = PathBuf::from(home).join(".local").join("bin").join(bin_name);
  p.is_file().then_some(p)
}

fn find_claude_desktop_bundled() -> Option<PathBuf> {
  #[cfg(windows)]
  {
    let appdata = std::env::var_os("APPDATA")?;
    let root = PathBuf::from(appdata).join("Claude").join("claude-code");
    let dirs: Vec<String> = std::fs::read_dir(&root)
      .ok()?
      .filter_map(|e| e.ok())
      .filter(|e| e.path().join("claude.exe").is_file())
      .map(|e| e.file_name().to_string_lossy().to_string())
      .collect();
    let best = pick_highest_version_dir(&dirs)?;
    let p = root.join(best).join("claude.exe");
    return p.is_file().then_some(p);
  }
  #[cfg(not(windows))]
  {
    None
  }
}

/// Kiểm tra tệp thực thi có phải là wrapper `.cmd` / `.bat` của Windows hay không.
pub fn is_batch_wrapper(path: &Path) -> bool {
  path
    .extension()
    .and_then(|e| e.to_str())
    .is_some_and(|ext| ext.eq_ignore_ascii_case("cmd") || ext.eq_ignore_ascii_case("bat"))
}

/// Làm phẳng `\r` / `\n` thành khoảng trắng cho tham số `argv` khi gọi qua `.cmd` / `.bat` trên Windows
/// (tránh lỗi `InvalidInput: batch file arguments are invalid` của stdlib CVE-2024-24576).
pub fn sanitize_batch_arg(arg: &str) -> String {
  if !arg.contains(['\r', '\n']) {
    return arg.to_string();
  }
  let mut out = String::with_capacity(arg.len());
  let mut chars = arg.chars().peekable();
  while let Some(c) = chars.next() {
    if c == '\r' {
      if chars.peek() == Some(&'\n') {
        chars.next();
      }
      out.push(' ');
    } else if c == '\n' {
      out.push(' ');
    } else {
      out.push(c);
    }
  }
  out
}

#[cfg(windows)]
fn unwrap_npm_claude_exe(cmd_path: &Path) -> Option<PathBuf> {
  if !is_batch_wrapper(cmd_path) {
    return None;
  }
  let dir = cmd_path.parent()?;
  for rel in [
    r"claude.exe",
    r"node_modules\@anthropic-ai\claude-code\bin\claude.exe",
    r"node_modules\@anthropic-ai\claude-code\claude.exe",
  ] {
    let cand = dir.join(rel);
    if cand.is_file() {
      return Some(cand);
    }
  }
  None
}

#[cfg(windows)]
fn unwrap_sibling_agy_exe(cmd_path: &Path) -> Option<PathBuf> {
  if !is_batch_wrapper(cmd_path) {
    return None;
  }
  let dir = cmd_path.parent()?;
  for rel in ["agy.exe", r"..\agy.exe", r"..\bin\agy.exe"] {
    let cand = dir.join(rel);
    if cand.is_file() {
      return Some(cand);
    }
  }
  None
}

pub fn resolve_claude_cli(override_path: Option<&Path>) -> Option<(PathBuf, &'static str)> {
  if let Some(custom) = override_path.filter(|p| p.is_file()) {
    #[cfg(windows)]
    if let Some(exe) = unwrap_npm_claude_exe(custom) {
      return Some((exe, "custom"));
    }
    return Some((custom.to_path_buf(), "custom"));
  }
  if let Some(p) = find_claude_standalone() {
    return Some((p, "standalone"));
  }
  #[cfg(windows)]
  {
    if let Some(p) = find_in_path(&["claude.exe"]) {
      return Some((p, "path"));
    }
    if let Some(p) = find_claude_desktop_bundled() {
      return Some((p, "desktop"));
    }
    if let Some(local) = std::env::var_os("LOCALAPPDATA") {
      let lb = PathBuf::from(local);
      for cand in [
        lb.join("Programs").join("claude").join("bin").join("claude.exe"),
        lb.join("Programs").join("claude").join("claude.exe"),
        lb.join("Microsoft").join("WinGet").join("Links").join("claude.exe"),
      ] {
        if cand.is_file() {
          return Some((cand, "localappdata"));
        }
      }
    }
    if let Some(home) = std::env::var_os("USERPROFILE") {
      let hb = PathBuf::from(home);
      for cand in [
        hb.join("scoop").join("shims").join("claude.exe"),
        hb.join(".volta").join("bin").join("claude.exe"),
      ] {
        if cand.is_file() {
          return Some((cand, "userprofile"));
        }
      }
    }
    if let Some(p) = find_in_path(&["claude.cmd"]) {
      if let Some(exe) = unwrap_npm_claude_exe(&p) {
        return Some((exe, "path"));
      }
      return Some((p, "path"));
    }
    if let Some(appdata) = std::env::var_os("APPDATA") {
      let npm_cmd = PathBuf::from(appdata).join("npm").join("claude.cmd");
      if npm_cmd.is_file() {
        if let Some(exe) = unwrap_npm_claude_exe(&npm_cmd) {
          return Some((exe, "npm"));
        }
        return Some((npm_cmd, "npm"));
      }
    }
    if let Some(local) = std::env::var_os("LOCALAPPDATA") {
      let pnpm_cmd = PathBuf::from(local).join("pnpm").join("claude.cmd");
      if pnpm_cmd.is_file() {
        return Some((pnpm_cmd, "pnpm"));
      }
    }
  }
  #[cfg(not(windows))]
  {
    if let Some(p) = find_in_path(&["claude"]) {
      return Some((p, "path"));
    }
  }
  None
}

pub fn resolve_agy_cli(override_path: Option<&Path>) -> Option<(PathBuf, &'static str)> {
  if let Some(custom) = override_path.filter(|p| p.is_file()) {
    #[cfg(windows)]
    if let Some(exe) = unwrap_sibling_agy_exe(custom) {
      return Some((exe, "custom"));
    }
    return Some((custom.to_path_buf(), "custom"));
  }
  #[cfg(windows)]
  {
    if let Some(p) = find_in_path(&["agy.exe"]) {
      return Some((p, "path"));
    }
    if let Some(local_appdata) = std::env::var_os("LOCALAPPDATA") {
      let lb = PathBuf::from(local_appdata);
      for cand in [
        lb.join("agy").join("bin").join("agy.exe"),
        lb.join("Programs").join("Antigravity").join("bin").join("agy.exe"),
        lb.join("Programs").join("agy").join("bin").join("agy.exe"),
        lb.join("Microsoft").join("WinGet").join("Links").join("agy.exe"),
      ] {
        if cand.is_file() {
          return Some((cand, "localappdata"));
        }
      }
    }
    if let Some(home) = std::env::var_os("USERPROFILE") {
      let p = PathBuf::from(home).join(".local").join("bin").join("agy.exe");
      if p.is_file() {
        return Some((p, "userprofile"));
      }
    }
    if let Some(p) = find_in_path(&["agy.cmd"]) {
      if let Some(exe) = unwrap_sibling_agy_exe(&p) {
        return Some((exe, "path"));
      }
      return Some((p, "path"));
    }
    if let Some(local_appdata) = std::env::var_os("LOCALAPPDATA") {
      let lb = PathBuf::from(local_appdata);
      for cand in [
        lb.join("Programs").join("Antigravity").join("bin").join("agy.cmd"),
        lb.join("Programs").join("agy").join("bin").join("agy.cmd"),
        lb.join("agy").join("bin").join("agy.cmd"),
      ] {
        if cand.is_file() {
          if let Some(exe) = unwrap_sibling_agy_exe(&cand) {
            return Some((exe, "localappdata"));
          }
          return Some((cand, "localappdata"));
        }
      }
    }
    if let Some(appdata) = std::env::var_os("APPDATA") {
      let npm_cmd = PathBuf::from(appdata).join("npm").join("agy.cmd");
      if npm_cmd.is_file() {
        return Some((npm_cmd, "npm"));
      }
    }
  }
  #[cfg(not(windows))]
  {
    if let Some(p) = find_in_path(&["agy"]) {
      return Some((p, "path"));
    }
    if let Some(home) = std::env::var_os("HOME") {
      let p = PathBuf::from(home).join(".local").join("bin").join("agy");
      if p.is_file() {
        return Some((p, "local"));
      }
    }
  }
  None
}

/// Dọn sạch các thư mục làm việc tạm `run_*` cũ sót lại từ phiên trước trong `%TEMP%\filmforge-ai-ws`.
pub fn cleanup_stale_ai_workspaces() {
  let ws_root = std::env::temp_dir().join("filmforge-ai-ws");
  let Ok(entries) = std::fs::read_dir(&ws_root) else {
    return;
  };
  for entry in entries.flatten() {
    let name = entry.file_name().to_string_lossy().into_owned();
    if name.starts_with("run_") {
      let _ = std::fs::remove_dir_all(entry.path());
    }
  }
}

/// Tạo và trả về thư mục tạm rỗng `%TEMP%\filmforge-ai-empty` để tương thích kiểm thử cơ sở.
pub fn ensure_empty_ai_workspace() -> AppResult<PathBuf> {
  let dir = std::env::temp_dir().join("filmforge-ai-empty");
  std::fs::create_dir_all(&dir)?;
  Ok(dir)
}

/// Thư mục làm việc tạm cô lập riêng cho từng tiến trình CLI (`%TEMP%\filmforge-ai-ws\run_<uuid>`),
/// tự dọn sạch khi tiến trình kết thúc mà không bao giờ đụng chạm tiến trình CLI khác đang chạy song song.
struct TempAiWorkspace(PathBuf);

impl TempAiWorkspace {
  fn new() -> AppResult<Self> {
    let dir = std::env::temp_dir()
      .join("filmforge-ai-ws")
      .join(format!("run_{}_{}_{}", std::process::id(), std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0), RUN_SEQ.fetch_add(1, Ordering::SeqCst)));
    std::fs::create_dir_all(&dir)?;
    Ok(Self(dir))
  }

  fn path(&self) -> &Path {
    &self.0
  }
}

impl Drop for TempAiWorkspace {
  fn drop(&mut self) {
    let _ = std::fs::remove_dir_all(&self.0);
  }
}

struct ActivePidGuard<'a> {
  set: &'a Mutex<HashSet<u32>>,
  pid: Option<u32>,
}

impl<'a> ActivePidGuard<'a> {
  fn register(set: &'a Mutex<HashSet<u32>>, pid: Option<u32>) -> Self {
    if let (Some(id), Ok(mut g)) = (pid, set.lock()) {
      g.insert(id);
    }
    Self { set, pid }
  }
}

impl Drop for ActivePidGuard<'_> {
  fn drop(&mut self) {
    if let (Some(id), Ok(mut g)) = (self.pid.take(), self.set.lock()) {
      g.remove(&id);
    }
  }
}

/// Chờ `child` thoát tối đa `grace` (dùng sau khi kill cây tiến trình để không treo luồng gọi).
async fn wait_child_bounded(child: &mut tokio::process::Child, grace: Duration) -> bool {
  tokio::time::timeout(grace, child.wait()).await.is_ok()
}

type PipeBuf = std::sync::Arc<Mutex<Vec<u8>>>;

fn pipe_buf_to_string(buf: &PipeBuf) -> String {
  let g = buf.lock().unwrap_or_else(|e| e.into_inner());
  String::from_utf8_lossy(&g).into_owned()
}

/// Chờ luồng đọc pipe tối đa `grace`; quá hạn (tiến trình cháu giữ pipe mở) thì hủy và vẫn trả phần đã đọc được trong `buf`.
async fn join_reader_bounded(
  mut reader: tokio::task::JoinHandle<()>,
  buf: &PipeBuf,
  grace: Duration,
) -> String {
  if tokio::time::timeout(grace, &mut reader).await.is_err() {
    reader.abort();
  }
  pipe_buf_to_string(buf)
}

/// Đọc pipe dần vào `buf` dùng chung để nếu bị hủy giữa chừng thì phần đã đọc vẫn còn.
async fn read_pipe_into<R: tokio::io::AsyncRead + Unpin>(
  mut pipe: Option<R>,
  max_bytes: usize,
  buf: PipeBuf,
) {
  let Some(ref mut reader) = pipe else {
    return;
  };
  let mut chunk = [0u8; 4096];
  loop {
    match reader.read(&mut chunk).await {
      Ok(0) | Err(_) => break,
      Ok(n) => {
        let mut g = buf.lock().unwrap_or_else(|e| e.into_inner());
        if g.len() < max_bytes {
          let take = n.min(max_bytes - g.len());
          g.extend_from_slice(&chunk[..take]);
        }
      }
    }
  }
}

pub fn configure_claude_command(cmd: &mut tokio::process::Command) {
  cmd.kill_on_drop(true);
  cmd.env("CLAUDE_CODE_DISABLE_AUTO_MEMORY", "1");
  for key in CLAUDE_REMOVED_ENV_VARS {
    cmd.env_remove(key);
  }
  #[cfg(windows)]
  cmd.creation_flags(CREATE_NO_WINDOW);
}

pub fn configure_agy_command(cmd: &mut tokio::process::Command) {
  cmd.kill_on_drop(true);
  #[cfg(windows)]
  cmd.creation_flags(CREATE_NO_WINDOW);
}

#[cfg(windows)]
pub async fn kill_process_tree_async(pid: u32) {
  let mut cmd = tokio::process::Command::new("taskkill");
  cmd
    .args(["/PID", &pid.to_string(), "/T", "/F"])
    .stdin(Stdio::null())
    .stdout(Stdio::null())
    .stderr(Stdio::null())
    .creation_flags(CREATE_NO_WINDOW);
  let _ = cmd.status().await;
}

#[cfg(not(windows))]
pub async fn kill_process_tree_async(pid: u32) {
  let _ = tokio::process::Command::new("kill")
    .args(["-9", &pid.to_string()])
    .status()
    .await;
}

#[cfg(windows)]
pub fn kill_process_tree_sync(pid: u32) {
  use std::os::windows::process::CommandExt;
  let _ = std::process::Command::new("taskkill")
    .args(["/PID", &pid.to_string(), "/T", "/F"])
    .stdin(Stdio::null())
    .stdout(Stdio::null())
    .stderr(Stdio::null())
    .creation_flags(CREATE_NO_WINDOW)
    .status();
}

#[cfg(not(windows))]
pub fn kill_process_tree_sync(pid: u32) {
  let _ = std::process::Command::new("kill")
    .args(["-9", &pid.to_string()])
    .status();
}

fn strip_ansi_and_compact_err(raw: &str, max_chars: usize) -> String {
  let mut no_ansi = String::with_capacity(raw.len());
  let mut chars = raw.chars().peekable();
  while let Some(c) = chars.next() {
    if c == '\x1b' && chars.peek() == Some(&'[') {
      chars.next();
      while let Some(&nc) = chars.peek() {
        chars.next();
        if nc.is_ascii_alphabetic() {
          break;
        }
      }
    } else if c == '\r' {
      continue;
    } else {
      no_ansi.push(c);
    }
  }
  let clean_urls = strip_raw_urls(no_ansi.trim());
  let collapsed = clean_urls
    .lines()
    .map(str::trim)
    .filter(|l| !l.is_empty())
    .collect::<Vec<_>>()
    .join(" · ");
  let count = collapsed.chars().count();
  if count <= max_chars {
    collapsed
  } else {
    let head: String = collapsed.chars().take(max_chars).collect();
    format!("{head}…")
  }
}

fn friendly_cli_error(provider: &str, fail: &CliRunFailure) -> String {
  let name = if provider == "agy" {
    "AGY CLI"
  } else {
    "Claude CLI"
  };
  match fail.code.as_str() {
    "CLI_NOT_FOUND" => {
      if provider == "agy" {
        "Chưa tìm thấy AGY CLI (`agy.exe`). Hãy cài đặt Google Antigravity CLI hoặc chọn đường dẫn trong Cài đặt › Nguồn AI.".to_string()
      } else {
        "Chưa tìm thấy Claude CLI (`claude.exe`). Hãy cài đặt Claude Code CLI hoặc chọn đường dẫn trong Cài đặt › Nguồn AI.".to_string()
      }
    }
    "AUTH_REQUIRED" => {
      if provider == "agy" {
        "AGY CLI chưa đăng nhập. Anh hãy mở cửa sổ Terminal / PowerShell bên ngoài và gõ lệnh `agy` để tự đăng nhập chính chủ, sau đó quay lại bấm Kiểm tra kết nối.".to_string()
      } else {
        "Claude CLI chưa đăng nhập. Anh hãy mở cửa sổ Terminal / PowerShell bên ngoài và gõ lệnh `claude auth login` để tự đăng nhập chính chủ, sau đó quay lại bấm Kiểm tra kết nối.".to_string()
      }
    }
    "QUOTA_LIMIT" | "QUOTA_EXHAUSTED" => format!(
      "{name} đã chạm hạn mức sử dụng (quota). {}",
      strip_ansi_and_compact_err(&fail.message, 260)
    ),
    "RUN_CANCELLED" => "Đã dừng tác vụ AI theo yêu cầu.".to_string(),
    _ => format!("{name}: {}", strip_ansi_and_compact_err(&fail.message, 320)),
  }
}

// ---------- Rà soát cú pháp cơ sở (hỗ trợ AI kiểm tra chính xác tuyệt đối) ----------

pub struct AiCliManager {
  agy_mutex: tokio::sync::Mutex<()>,
  active_pids: Mutex<HashSet<u32>>,
  cancel_gen: AtomicU64,
  cancel_notify: tokio::sync::Notify,
  busy_count: AtomicUsize,
  claude_cache: Mutex<Option<(String, Instant, ClaudeCliStatus)>>,
  agy_cache: Mutex<Option<(String, Instant, AgyCliStatus)>>,
  agy_last_auth: Mutex<String>,
}

impl Default for AiCliManager {
  fn default() -> Self {
    Self::new()
  }
}

impl AiCliManager {
  pub fn new() -> Self {
    cleanup_stale_ai_workspaces();
    Self {
      agy_mutex: tokio::sync::Mutex::new(()),
      active_pids: Mutex::new(HashSet::new()),
      cancel_gen: AtomicU64::new(0),
      cancel_notify: tokio::sync::Notify::new(),
      busy_count: AtomicUsize::new(0),
      claude_cache: Mutex::new(None),
      agy_cache: Mutex::new(None),
      agy_last_auth: Mutex::new("unknown".to_string()),
    }
  }

  pub fn invalidate_caches(&self) {
    if let Ok(mut g) = self.claude_cache.lock() {
      *g = None;
    }
    if let Ok(mut g) = self.agy_cache.lock() {
      *g = None;
    }
  }

  pub fn is_busy(&self) -> bool {
    self.busy_count.load(Ordering::SeqCst) > 0
  }

  pub async fn cancel_active(&self) -> usize {
    self.cancel_gen.fetch_add(1, Ordering::SeqCst);
    self.cancel_notify.notify_waiters();
    let pids: Vec<u32> = self
      .active_pids
      .lock()
      .map(|s| s.iter().copied().collect())
      .unwrap_or_default();
    let count = pids.len();
    for pid in pids {
      kill_process_tree_async(pid).await;
    }
    count
  }

  pub fn cancel_active_sync(&self) {
    self.cancel_gen.fetch_add(1, Ordering::SeqCst);
    self.cancel_notify.notify_waiters();
    let pids: Vec<u32> = self
      .active_pids
      .lock()
      .map(|s| s.iter().copied().collect())
      .unwrap_or_default();
    for pid in pids {
      kill_process_tree_sync(pid);
    }
  }

  pub async fn probe_claude(&self, settings: &Settings, force_fresh: bool) -> ClaudeCliStatus {
    let resolved = resolve_claude_cli(settings.claude_cli_path.as_deref());
    let Some((bin_path, source)) = resolved else {
      return ClaudeCliStatus {
        installed: false,
        path: None,
        source: None,
        version: None,
        logged_in: false,
        email: None,
        subscription: None,
        auth_hint: Some(
          "Chưa cài đặt Claude CLI. Cài Claude Code CLI rồi mở Terminal chạy `claude auth login`."
            .to_string(),
        ),
      };
    };

    let cache_key = bin_path.to_string_lossy().to_string();
    if !force_fresh {
      if let Ok(guard) = self.claude_cache.lock() {
        if let Some((ref k, at, ref st)) = *guard {
          if k == &cache_key && at.elapsed() < Duration::from_secs(PROBE_CACHE_TTL_SECS) {
            return st.clone();
          }
        }
      }
    }

    let version = self
      .run_quick_probe(true, &bin_path, &["--version"], 12)
      .await
      .map(|(_, out, err)| if out.is_empty() { err } else { out })
      .filter(|s| !s.is_empty());

    let mut logged_in = false;
    let mut email = None;
    let mut subscription = None;
    if let Some((exit_ok, out, err)) = self
      .run_quick_probe(true, &bin_path, &["auth", "status"], 15)
      .await
    {
      if let Ok(v) = serde_json::from_str::<Value>(&out) {
        logged_in = v.get("loggedIn").and_then(Value::as_bool).unwrap_or(false);
        email = v
          .get("email")
          .and_then(Value::as_str)
          .map(str::to_string)
          .filter(|s| !s.is_empty());
        subscription = v
          .get("subscriptionType")
          .and_then(Value::as_str)
          .map(str::to_string)
          .filter(|s| !s.is_empty());
      } else {
        let combined = format!("{out}\n{err}").to_lowercase();
        logged_in = exit_ok && !combined.contains("not logged in");
      }
    }

    let auth_hint = if logged_in {
      None
    } else {
      Some(
        "Chưa đăng nhập Claude CLI — mở Terminal / PowerShell và gõ: claude auth login".to_string(),
      )
    };

    let status = ClaudeCliStatus {
      installed: true,
      path: Some(cache_key.clone()),
      source: Some(source.to_string()),
      version,
      logged_in,
      email,
      subscription,
      auth_hint,
    };

    if let Ok(mut guard) = self.claude_cache.lock() {
      *guard = Some((cache_key, Instant::now(), status.clone()));
    }
    status
  }

  async fn run_quick_probe(
    &self,
    is_claude: bool,
    path: &Path,
    args: &[&str],
    timeout_secs: u64,
  ) -> Option<(bool, String, String)> {
    let ws = TempAiWorkspace::new().ok();
    let mut cmd = tokio::process::Command::new(path);
    if is_claude {
      configure_claude_command(&mut cmd);
    } else {
      configure_agy_command(&mut cmd);
    }
    if let Some(ref w) = ws {
      cmd.current_dir(w.path());
    }
    cmd
      .args(args)
      .stdin(Stdio::null())
      .stdout(Stdio::piped())
      .stderr(Stdio::piped());
    let mut child = cmd.spawn().ok()?;
    let pid = child.id();
    // Không đăng ký tiến trình probe ngắn hạn vào `active_pids` để bấm "⏹ Hủy" tác vụ AI không giết nhầm `auth status` làm bẩn cache đăng nhập!
    let stdout_pipe = child.stdout.take();
    let stderr_pipe = child.stderr.take();
    let (out_buf, err_buf) = (PipeBuf::default(), PipeBuf::default());
    let out_reader = tokio::spawn(read_pipe_into(stdout_pipe, 512 * 1024, out_buf.clone()));
    let err_reader = tokio::spawn(read_pipe_into(stderr_pipe, 64 * 1024, err_buf.clone()));

    let wait_res = tokio::time::timeout(Duration::from_secs(timeout_secs), child.wait()).await;
    if wait_res.is_err() {
      if let Some(id) = pid {
        kill_process_tree_async(id).await;
      }
      let _ = wait_child_bounded(&mut child, Duration::from_secs(5)).await;
      out_reader.abort();
      err_reader.abort();
      return None;
    }

    let status = wait_res.ok()?.ok()?;
    let stdout = join_reader_bounded(out_reader, &out_buf, Duration::from_secs(2)).await;
    let stderr = join_reader_bounded(err_reader, &err_buf, Duration::from_secs(2)).await;
    Some((
      status.success(),
      stdout.trim().to_string(),
      stderr.trim().to_string(),
    ))
  }

  pub async fn probe_agy(&self, settings: &Settings, force_fresh: bool) -> AgyCliStatus {
    let resolved = resolve_agy_cli(settings.agy_cli_path.as_deref());
    let Some((bin_path, source)) = resolved else {
      return AgyCliStatus {
        installed: false,
        path: None,
        source: None,
        version: None,
        version_supported: false,
        auth_state: "required".to_string(),
        logged_in: false,
        models: Vec::new(),
        auth_hint: Some(
          "Chưa cài đặt AGY CLI (`agy.exe`). Hãy cài Antigravity CLI (>= 1.1.8) hoặc chọn đường dẫn trong Cài đặt."
            .to_string(),
        ),
      };
    };

    let cache_key = bin_path.to_string_lossy().to_string();
    if !force_fresh {
      if let Ok(guard) = self.agy_cache.lock() {
        if let Some((ref k, at, ref st)) = *guard {
          if k == &cache_key && at.elapsed() < Duration::from_secs(PROBE_CACHE_TTL_SECS) {
            return st.clone();
          }
        }
      }
    }

    let version = self
      .run_quick_probe(false, &bin_path, &["--version"], 8)
      .await
      .map(|(_, out, err)| if out.is_empty() { err } else { out })
      .filter(|s| !s.is_empty());

    let version_supported = version
      .as_deref()
      .and_then(parse_version_tuple)
      .is_some_and(|v| v >= MIN_AGY_VERSION);

    let mut models = Vec::new();
    let mut auth_state = self
      .agy_last_auth
      .lock()
      .map(|s| s.clone())
      .unwrap_or_else(|_| "unknown".to_string());

    if version_supported {
      if let Some((exit_ok, out, err)) =
        self.run_quick_probe(false, &bin_path, &["models"], 15).await
      {
        models = parse_agy_models_output(&out);
        let combined = format!("{out}\n{err}");
        if !models.is_empty() && exit_ok {
          auth_state = "ready".to_string();
          if let Ok(mut g) = self.agy_last_auth.lock() {
            *g = "ready".to_string();
          }
        } else if classify_agy_error(&combined) == "AUTH_REQUIRED" {
          auth_state = "required".to_string();
          if let Ok(mut g) = self.agy_last_auth.lock() {
            *g = "required".to_string();
          }
        }
      }
    }

    let logged_in = auth_state == "ready";
    let auth_hint = if !version_supported {
      Some(
        "Phiên bản AGY CLI cần từ 1.1.8 trở lên để hỗ trợ `stream-json` ổn định (mở Terminal chạy `agy update`)."
          .to_string(),
      )
    } else if auth_state == "required" {
      Some(
        "AGY CLI chưa đăng nhập — mở Terminal / PowerShell bên ngoài và gõ lệnh `agy` để đăng nhập chính chủ."
          .to_string(),
      )
    } else if auth_state == "unknown" {
      Some(
        "Bấm 'Kiểm tra kết nối' để xác nhận phiên đăng nhập AGY CLI (hoặc mở Terminal gõ `agy` nếu chưa đăng nhập)."
          .to_string(),
      )
    } else {
      None
    };

    let status = AgyCliStatus {
      installed: true,
      path: Some(cache_key.clone()),
      source: Some(source.to_string()),
      version,
      version_supported,
      auth_state,
      logged_in,
      models,
      auth_hint,
    };

    if let Ok(mut guard) = self.agy_cache.lock() {
      *guard = Some((cache_key, Instant::now(), status.clone()));
    }
    status
  }

  pub async fn full_status(&self, settings: &Settings, force_fresh: bool) -> AiProvidersStatus {
    let (claude, agy) = tokio::join!(
      self.probe_claude(settings, force_fresh),
      self.probe_agy(settings, force_fresh)
    );
    let codex = resolve_codex_cli();
    AiProvidersStatus {
      claude,
      agy,
      codex: CodexCliStatus { installed: codex.is_some(), path: codex.map(|p| p.to_string_lossy().to_string()) },
      busy: self.is_busy(),
    }
  }

  async fn run_claude_once(
    &self,
    settings: &Settings,
    system_prompt: &str,
    user_prompt: &str,
    json_schema: Option<&str>,
    timeout_secs: u64,
    start_gen: u64,
  ) -> Result<CliRunSuccess, CliRunFailure> {
    let Some((bin_path, _)) = resolve_claude_cli(settings.claude_cli_path.as_deref()) else {
      return Err(CliRunFailure {
        code: "CLI_NOT_FOUND".to_string(),
        message: "Không tìm thấy tệp thực thi Claude CLI.".to_string(),
      });
    };

    let mut args = build_claude_args(
      system_prompt,
      Some(settings.claude_model.as_str()),
      json_schema,
    )
    .and_then(|mut a| {
      push_effort(&mut a, settings.effort.as_deref())?;
      Ok(a)
    })
    .map_err(|e| CliRunFailure {
      code: "INVALID_ARGS".to_string(),
      message: e.to_string(),
    })?;
    if is_batch_wrapper(&bin_path) {
      for arg in &mut args {
        *arg = sanitize_batch_arg(arg);
      }
    }

    let ws = TempAiWorkspace::new().map_err(|e| CliRunFailure {
      code: "WORKSPACE_ERROR".to_string(),
      message: e.to_string(),
    })?;

    let mut cmd = tokio::process::Command::new(&bin_path);
    configure_claude_command(&mut cmd);
    cmd
      .args(&args)
      .current_dir(ws.path())
      .stdin(Stdio::piped())
      .stdout(Stdio::piped())
      .stderr(Stdio::piped());

    let mut child = cmd.spawn().map_err(|e| CliRunFailure {
      code: "SPAWN_FAILED".to_string(),
      message: format!("Không chạy được Claude CLI: {e}"),
    })?;

    let pid = child.id();
    let _pid_guard = ActivePidGuard::register(&self.active_pids, pid);

    if self.cancel_gen.load(Ordering::SeqCst) != start_gen {
      if let Some(id) = pid {
        kill_process_tree_async(id).await;
      }
      let _ = wait_child_bounded(&mut child, Duration::from_secs(5)).await;
      return Err(CliRunFailure {
        code: "RUN_CANCELLED".to_string(),
        message: "Đã hủy.".to_string(),
      });
    }

    let stdout_pipe = child.stdout.take();
    let stderr_pipe = child.stderr.take();

    let (out_buf, err_buf) = (PipeBuf::default(), PipeBuf::default());
    let out_reader = tokio::spawn(read_pipe_into(stdout_pipe, 4 * 1024 * 1024, out_buf.clone()));
    let err_reader = tokio::spawn(read_pipe_into(stderr_pipe, 64 * 1024, err_buf.clone()));

    // Ghi stdin trên task riêng: kịch bản dài vượt bộ đệm ống mà CLI treo không đọc thì vẫn bị hẹn giờ bên dưới cắt
    let stdin_writer = child.stdin.take().map(|mut stdin| {
      let data = user_prompt.as_bytes().to_vec();
      tokio::spawn(async move {
        let _ = stdin.write_all(&data).await;
        let _ = stdin.shutdown().await;
      })
    });

    enum WaitOutcome {
      Exited(std::io::Result<std::process::ExitStatus>),
      TimedOut,
      Cancelled,
    }

    let cancel_fut = async {
      loop {
        let notified = self.cancel_notify.notified();
        if self.cancel_gen.load(Ordering::SeqCst) != start_gen {
          return;
        }
        notified.await;
      }
    };

    let outcome = tokio::select! {
      res = tokio::time::timeout(Duration::from_secs(timeout_secs), child.wait()) => {
        match res {
          Ok(st) => WaitOutcome::Exited(st),
          Err(_) => WaitOutcome::TimedOut,
        }
      }
      _ = cancel_fut => {
        WaitOutcome::Cancelled
      }
    };

    let mut timed_out = false;
    let mut exit_ok = false;
    match &outcome {
      WaitOutcome::Exited(st) => {
        exit_ok = st.as_ref().ok().is_some_and(|s| s.success());
      }
      WaitOutcome::TimedOut => {
        timed_out = true;
        if let Some(id) = pid {
          kill_process_tree_async(id).await;
        }
        let _ = wait_child_bounded(&mut child, Duration::from_secs(5)).await;
      }
      WaitOutcome::Cancelled => {
        if let Some(id) = pid {
          kill_process_tree_async(id).await;
        }
        let _ = wait_child_bounded(&mut child, Duration::from_secs(5)).await;
      }
    }
    drop(_pid_guard);
    if let Some(h) = stdin_writer {
      h.abort();
    }

    let stdout = join_reader_bounded(out_reader, &out_buf, Duration::from_secs(2)).await;
    let stderr = join_reader_bounded(err_reader, &err_buf, Duration::from_secs(2)).await;

    if self.cancel_gen.load(Ordering::SeqCst) != start_gen
      || matches!(outcome, WaitOutcome::Cancelled)
    {
      return Err(CliRunFailure {
        code: "RUN_CANCELLED".to_string(),
        message: "Đã hủy.".to_string(),
      });
    }
    if timed_out {
      return Err(CliRunFailure {
        code: "PROCESS_TIMEOUT".to_string(),
        message: format!("Quá thời gian chờ ({timeout_secs}s), đã tự dừng tiến trình."),
      });
    }

    match parse_claude_output(&stdout, &stderr, exit_ok) {
      Ok((text, structured)) => Ok(CliRunSuccess { text, structured }),
      Err((code, message)) => {
        if code == "AUTH_REQUIRED" {
          if let Ok(mut g) = self.claude_cache.lock() {
            *g = None;
          }
        }
        Err(CliRunFailure { code, message })
      }
    }
  }

  async fn run_agy_once(
    &self,
    settings: &Settings,
    combined_prompt: &str,
    json_schema: Option<&str>,
    timeout_secs: u64,
    start_gen: u64,
  ) -> Result<CliRunSuccess, CliRunFailure> {
    // Đảm bảo chỉ chạy duy nhất 1 tiến trình AGY tại một thời điểm
    let _agy_turn = self.agy_mutex.lock().await;
    if self.cancel_gen.load(Ordering::SeqCst) != start_gen {
      return Err(CliRunFailure {
        code: "RUN_CANCELLED".to_string(),
        message: "Đã hủy.".to_string(),
      });
    }

    let Some((bin_path, _)) = resolve_agy_cli(settings.agy_cli_path.as_deref()) else {
      return Err(CliRunFailure {
        code: "CLI_NOT_FOUND".to_string(),
        message: "Không tìm thấy tệp thực thi AGY CLI.".to_string(),
      });
    };

    let cache_key = bin_path.to_string_lossy().to_string();
    let cached_ver_ok = self
      .agy_cache
      .lock()
      .ok()
      .and_then(|g| {
        g.as_ref().and_then(|(k, _, st)| {
          (k == &cache_key && st.version_supported).then_some(true)
        })
      })
      .unwrap_or(false);

    if !cached_ver_ok {
      let ver_check = self
        .run_quick_probe(false, &bin_path, &["--version"], 8)
        .await
        .map(|(_, o, e)| if o.is_empty() { e } else { o })
        .unwrap_or_default();
      if !parse_version_tuple(&ver_check).is_some_and(|v| v >= MIN_AGY_VERSION) {
        return Err(CliRunFailure {
          code: "VERSION_UNSUPPORTED".to_string(),
          message: format!(
            "AGY CLI cần phiên bản >= 1.1.8 để chạy stream-json ổn định (đang thấy: {}).",
            if ver_check.is_empty() {
              "không rõ"
            } else {
              ver_check.as_str()
            }
          ),
        });
      }
    }

    let is_batch = is_batch_wrapper(&bin_path);
    let prompt_for_build = if is_batch {
      // Tuyệt đối không cắt đứt đôi JSON ở 7.000 UTF-16! Nếu chạy qua wrapper .cmd trên Windows,
      // nén bớt khoảng trắng thừa trong phần USER TASK JSON và kiểm tra trần 8.191 ký tự của cmd.exe.
      let compact = if let Some((head, json_tail)) = combined_prompt.split_once("\nUSER TASK:\n") {
        if let Ok(parsed_val) = serde_json::from_str::<Value>(json_tail.trim()) {
          let minified = serde_json::to_string(&parsed_val).unwrap_or_else(|_| json_tail.to_string());
          format!("{head}\nUSER TASK:\n{minified}")
        } else {
          combined_prompt.to_string()
        }
      } else {
        combined_prompt.to_string()
      };
      let estimated_cmd_utf16: usize = bin_path.to_string_lossy().encode_utf16().count()
        + compact.encode_utf16().count()
        + compact.chars().filter(|&c| c == '"' || c == '%').count() * 4
        + 260;
      if estimated_cmd_utf16 > 7_600 {
        return Err(CliRunFailure {
          code: "CMD_TOO_LONG".to_string(),
          message: "Nội dung kịch bản dài vượt giới hạn dòng lệnh `.cmd` của Windows cho AGY CLI — hãy chọn trực tiếp tệp `agy.exe` trong Cài đặt › Nguồn AI hoặc chuyển sang Claude CLI.".to_string(),
        });
      }
      compact
    } else {
      combined_prompt.to_string()
    };
    let mut args = build_agy_args(
      &prompt_for_build,
      timeout_secs,
      Some(settings.agy_model.as_str()),
    )
    .and_then(|mut a| {
      push_effort(&mut a, settings.effort.as_deref())?;
      if let Some(sc) = json_schema.map(str::trim).filter(|x| !x.is_empty()) {
        a.push("--json-schema".to_string());
        a.push(sc.to_string());
      }
      Ok(a)
    })
    .map_err(|e| CliRunFailure {
      code: "INVALID_ARGS".to_string(),
      message: e.to_string(),
    })?;
    if is_batch {
      for arg in &mut args {
        *arg = sanitize_batch_arg(arg);
      }
    }

    let ws = TempAiWorkspace::new().map_err(|e| CliRunFailure {
      code: "WORKSPACE_ERROR".to_string(),
      message: e.to_string(),
    })?;

    let mut cmd = tokio::process::Command::new(&bin_path);
    configure_agy_command(&mut cmd);
    cmd
      .args(&args)
      .current_dir(ws.path())
      .stdin(Stdio::null())
      .stdout(Stdio::piped())
      .stderr(Stdio::piped());

    let mut child = cmd.spawn().map_err(|e| CliRunFailure {
      code: "SPAWN_FAILED".to_string(),
      message: format!("Không chạy được AGY CLI: {e}"),
    })?;

    let pid = child.id();
    let _pid_guard = ActivePidGuard::register(&self.active_pids, pid);

    if self.cancel_gen.load(Ordering::SeqCst) != start_gen {
      if let Some(id) = pid {
        kill_process_tree_async(id).await;
      }
      let _ = wait_child_bounded(&mut child, Duration::from_secs(5)).await;
      return Err(CliRunFailure {
        code: "RUN_CANCELLED".to_string(),
        message: "Đã hủy.".to_string(),
      });
    }

    let stdout_pipe = child.stdout.take();
    let stderr_pipe = child.stderr.take();

    let (out_buf, err_buf) = (PipeBuf::default(), PipeBuf::default());
    let out_reader = tokio::spawn(read_pipe_into(stdout_pipe, 4 * 1024 * 1024, out_buf.clone()));
    let err_reader = tokio::spawn(read_pipe_into(stderr_pipe, 64 * 1024, err_buf.clone()));

    let effective_timeout = timeout_secs.max(60);
    enum AgyWaitOutcome {
      Exited(std::io::Result<std::process::ExitStatus>),
      TimedOut,
      Cancelled,
    }
    let cancel_fut = async {
      loop {
        let notified = self.cancel_notify.notified();
        if self.cancel_gen.load(Ordering::SeqCst) != start_gen {
          return;
        }
        notified.await;
      }
    };

    let outcome = tokio::select! {
      res = tokio::time::timeout(Duration::from_secs(effective_timeout), child.wait()) => {
        match res {
          Ok(st) => AgyWaitOutcome::Exited(st),
          Err(_) => AgyWaitOutcome::TimedOut,
        }
      }
      _ = cancel_fut => {
        AgyWaitOutcome::Cancelled
      }
    };

    let mut timed_out = false;
    let mut exit_ok = false;
    match &outcome {
      AgyWaitOutcome::Exited(st) => {
        exit_ok = st.as_ref().ok().is_some_and(|s| s.success());
      }
      AgyWaitOutcome::TimedOut => {
        timed_out = true;
        if let Some(id) = pid {
          kill_process_tree_async(id).await;
        }
        let _ = wait_child_bounded(&mut child, Duration::from_secs(5)).await;
      }
      AgyWaitOutcome::Cancelled => {
        if let Some(id) = pid {
          kill_process_tree_async(id).await;
        }
        let _ = wait_child_bounded(&mut child, Duration::from_secs(5)).await;
      }
    }
    drop(_pid_guard);

    let stdout = join_reader_bounded(out_reader, &out_buf, Duration::from_secs(2)).await;
    let stderr = join_reader_bounded(err_reader, &err_buf, Duration::from_secs(2)).await;

    if self.cancel_gen.load(Ordering::SeqCst) != start_gen
      || matches!(outcome, AgyWaitOutcome::Cancelled)
    {
      return Err(CliRunFailure {
        code: "RUN_CANCELLED".to_string(),
        message: "Đã hủy.".to_string(),
      });
    }
    if timed_out {
      return Err(CliRunFailure {
        code: "PROCESS_TIMEOUT".to_string(),
        message: format!("Quá thời gian chờ ({effective_timeout}s), đã tự dừng tiến trình AGY."),
      });
    }

    match parse_agy_stream_output(&stdout, &stderr, exit_ok) {
      Ok((text, structured)) => {
        if let Ok(mut g) = self.agy_last_auth.lock() {
          *g = "ready".to_string();
        }
        if let Ok(mut g) = self.agy_cache.lock() {
          *g = None;
        }
        Ok(CliRunSuccess { text, structured })
      }
      Err((code, message)) => {
        if code == "AUTH_REQUIRED" {
          if let Ok(mut g) = self.agy_last_auth.lock() {
            *g = "required".to_string();
          }
          if let Ok(mut g) = self.agy_cache.lock() {
            *g = None;
          }
        }
        Err(CliRunFailure { code, message })
      }
    }
  }

  /// Chạy 1 tác vụ văn bản/JSON với cơ chế tự động chuyển dự phòng khi chạm hạn mức (`QUOTA_LIMIT` / `QUOTA_EXHAUSTED`).
  async fn execute_with_fallback(
    &self,
    settings: &Settings,
    override_provider: Option<&str>,
    system_prompt: &str,
    user_prompt: &str,
    json_schema: Option<&str>,
    timeout_secs: u64,
  ) -> AppResult<(String, bool, CliRunSuccess)> {
    struct BusyGuard<'a>(&'a AtomicUsize);
    impl Drop for BusyGuard<'_> {
      fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::SeqCst);
      }
    }
    self.busy_count.fetch_add(1, Ordering::SeqCst);
    let _busy = BusyGuard(&self.busy_count);

    let start_gen = self.cancel_gen.load(Ordering::SeqCst);
    let primary = override_provider
      .map(|s| s.trim().to_ascii_lowercase())
      .filter(|s| s == "claude" || s == "agy")
      .unwrap_or_else(|| settings.ai_provider.clone());
    let secondary = if primary == "agy" { "claude" } else { "agy" };

    let run_provider = |prov: String| async move {
      if prov == "agy" {
        let mut full_prompt = String::new();
        full_prompt.push_str("SYSTEM INSTRUCTIONS:\n");
        full_prompt.push_str(system_prompt.trim());
        if let Some(schema) = json_schema.filter(|s| !s.trim().is_empty()) {
          full_prompt.push_str("\n\nREQUIRED OUTPUT JSON SCHEMA (Return ONLY valid JSON matching this schema, no markdown prose):\n");
          full_prompt.push_str(schema.trim());
        }
        full_prompt.push_str("\n\nUSER TASK:\n");
        full_prompt.push_str(user_prompt.trim());
        self
          .run_agy_once(settings, &full_prompt, json_schema, timeout_secs, start_gen)
          .await
      } else {
        self
          .run_claude_once(
            settings,
            system_prompt,
            user_prompt,
            json_schema,
            timeout_secs,
            start_gen,
          )
          .await
      }
    };

    match run_provider(primary.clone()).await {
      Ok(ok) => Ok((primary, false, ok)),
      Err(primary_err) => {
        if primary_err.code == "RUN_CANCELLED" {
          return Err(AppError::msg(friendly_cli_error(&primary, &primary_err)));
        }
        let can_fallback = settings.ai_auto_fallback
          && (is_quota_error_code(&primary_err.code)
            || (override_provider.is_none()
              && matches!(primary_err.code.as_str(), "CLI_NOT_FOUND" | "CMD_TOO_LONG")));
        if can_fallback {
          eprintln!(
            "Nguồn AI {} gặp lỗi ({}), tự chuyển dự phòng sang {}",
            primary,
            primary_err.code,
            secondary
          );
          match run_provider(secondary.to_string()).await {
            Ok(ok2) => return Ok((secondary.to_string(), true, ok2)),
            Err(sec_err) => {
              return Err(AppError::msg(format!(
                "{} | Đã thử chuyển dự phòng sang {} nhưng cũng thất bại: {}",
                friendly_cli_error(&primary, &primary_err),
                if secondary == "agy" {
                  "AGY CLI"
                } else {
                  "Claude CLI"
                },
                friendly_cli_error(secondary, &sec_err)
              )));
            }
          }
        }
        Err(AppError::msg(friendly_cli_error(&primary, &primary_err)))
      }
    }
  }

  /// Nút "Kiểm tra kết nối" trong Cài đặt › Nguồn AI.
  pub async fn test_connection(
    &self,
    settings: &Settings,
    provider: Option<&str>,
  ) -> AppResult<AiConnectionTestResult> {
    self.invalidate_caches();
    let t0 = Instant::now();
    let schema = r#"{"type":"object","properties":{"ready":{"type":"boolean"}},"required":["ready"],"additionalProperties":false}"#;
    let res = self
      .execute_with_fallback(
        settings,
        provider,
        "You are a connectivity health check. Reply strictly with JSON {\"ready\":true}.",
        "Return {\"ready\":true} now.",
        Some(schema),
        75,
      )
      .await;

    let latency_ms = t0.elapsed().as_millis() as u64;
    let fresh_status = self.full_status(settings, true).await;

    match res {
      Ok((prov, fb, ok_run)) => {
        let prov_label = if prov == "agy" { "AGY CLI" } else { "Claude CLI" };
        let ready_ok = ok_run
          .structured
          .as_ref()
          .and_then(|v| v.get("ready"))
          .and_then(Value::as_bool)
          .or_else(|| {
            extract_json_value_from_text(&ok_run.text)
              .and_then(|v| v.get("ready").and_then(Value::as_bool))
          })
          .unwrap_or_else(|| ok_run.text.to_ascii_lowercase().contains("ready"));

        if !ready_ok {
          return Ok(AiConnectionTestResult {
            ok: false,
            provider_used: prov,
            fallback_used: fb,
            latency_ms,
            message: format!(
              "{prov_label} phản hồi nhưng không đúng chuẩn JSON kiểm tra kết nối."
            ),
            status: fresh_status,
          });
        }

        let msg = if fb {
          format!("✓ Đã kết nối thành công qua {prov_label} (tự động dự phòng) sau {latency_ms} ms.")
        } else {
          format!("✓ Kết nối {prov_label} sẵn sàng ({latency_ms} ms).")
        };
        Ok(AiConnectionTestResult {
          ok: true,
          provider_used: prov,
          fallback_used: fb,
          latency_ms,
          message: msg,
          status: fresh_status,
        })
      }
      Err(err) => Ok(AiConnectionTestResult {
        ok: false,
        provider_used: provider.unwrap_or(&settings.ai_provider).to_string(),
        fallback_used: false,
        latency_ms,
        message: err.to_string(),
        status: fresh_status,
      }),
    }
  }


  /// Chạy 1 lượt trả JSON (ô Tả cảnh bay): trả (nguồn đã dùng, có chuyển dự phòng, JSON bóc được, văn bản thô).
  pub async fn run_json(
    &self,
    settings: &Settings,
    system_prompt: &str,
    user_prompt: &str,
    json_schema: Option<&str>,
    timeout_secs: u64,
  ) -> AppResult<(String, bool, Value, String)> {
    let (prov, fb, ok) = self
      .execute_with_fallback(settings, Some(settings.ai_provider.as_str()), system_prompt, user_prompt, json_schema, timeout_secs)
      .await?;
    let v = ok
      .structured
      .clone()
      .or_else(|| extract_json_value_from_text(&ok.text))
      .ok_or_else(|| AppError::msg(format!("AI trả lời nhưng không có JSON đúng khuôn: {}", truncate_utf16_safe(&ok.text, 400))))?;
    Ok((prov, fb, v, ok.text))
  }
}
