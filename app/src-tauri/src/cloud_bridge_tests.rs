//! Test tích hợp Trạm Mây (Đợt 2 · Phần C): cầu nối giả lập bằng Python (không gọi Google thật) + trạm mây giả HTTP.
use super::*;
use crate::db::open_akunarch_db_at;
use crate::gpu_queue::{save_comfy_cloud_config, EnqueueGpuJobInput, SaveComfyCloudConfigInput};
use rusqlite::params;
use serde_json::json;
use std::io::{Read, Write};
use std::sync::atomic::AtomicBool;

const TOKEN: &str = "c0ffee00c0ffee00c0ffee00c0ffee00c0ffee00c0ffee00c0ffee00c0ffee00";

const MOCK_BRIDGE: &str = r#"import json, os, sys, time
args = sys.argv[1:]
def ev(step, **kw):
    print("SELORSON_EVENT=" + json.dumps(dict(step=step, **kw)), flush=True)
def arg(name):
    return args[args.index(name) + 1]
if args and args[0] == "down":
    open(os.environ["MOCK_DOWN_MARKER"], "w").write("down")
    sys.exit(0)
if args and args[0] == "status":
    print(json.dumps({"ok": True, "sessions": [], "balance_cu": 996.49, "rate_cu_h": 0.0, "usage_cached": False}))
    sys.exit(0)
sc = os.environ.get("MOCK_SCENARIO", "ready")
open(os.environ["MOCK_ARGS_FILE"], "w").write(json.dumps(args))
ev("probe_session")
if sc == "no_gpu":
    ev("requesting_gpu", gpu="L4", attempt=1)
    ev("backoff", wait_s=60, attempt=1)
    ev("no_gpu", tried=["L4", "G4"])
    sys.exit(3)
ev("gpu_assigned", accelerator="L4", rate_cu_h=2.33)
if sc == "drive_timeout":
    ev("drive_consent_required", url="https://accounts.google.com/o/oauth2/auth?x=1#frag")
    ev("error", code="drive_consent_timeout", message="het han")
    sys.exit(5)
if sc == "drive_ack":
    ev("drive_consent_required", url="https://accounts.google.com/o/oauth2/v2/auth?login_hint=anh%40example.com", account="anh@example.com")
    secret = os.environ["MOCK_CONN_LINE"].split('#', 1)[1]
    print("colab noi Bearer " + secret, flush=True)
    print("stderr noi Bearer " + secret, file=sys.stderr, flush=True)
    ack = arg("--drive-ack-file")
    t0 = time.time()
    while not os.path.exists(ack):
        if time.time() - t0 > 20:
            ev("error", code="drive_consent_timeout", message="het han")
            sys.exit(5)
        time.sleep(0.05)
    print("ACK_SEEN", flush=True)
ev("drive_mounted")
ev("loading_models", done_gib=1.0, total_gib=2.0)
open(arg("--conn-file"), "w").write(os.environ["MOCK_CONN_LINE"])
ev("ready", outbox_day_dir="/content/drive/MyDrive/Selorson-Cloud-Outbox/2026-12-02")
marker = os.environ["MOCK_SHUTDOWN_MARKER"]
t0 = time.time()
while time.time() - t0 < 30 and not os.path.exists(marker):
    time.sleep(0.1)
ev("shutting_down")
ev("released", remaining=0, cu_spent=0.05)
sys.exit(0)
"#;

fn tmp_dir(tag: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!(
        "ak_cloudc_{tag}_{}",
        Utc::now().timestamp_nanos_opt().unwrap_or(7)
    ));
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn python_exe() -> PathBuf {
    [
        default_colab_python_path(),
        PathBuf::from(r"E:\Akunarch\repos\ComfyUI\.venv\Scripts\python.exe"),
    ]
    .into_iter()
    .find(|p| p.is_file())
    .unwrap_or_else(|| PathBuf::from("python"))
}

/// `.glb` glTF 2.0 tối giản; `ktx2 = true` thì khai báo `KHR_texture_basisu`.
fn make_glb(ktx2: bool, tag: &str) -> Vec<u8> {
    let mut js = if ktx2 {
        format!(r#"{{"asset":{{"version":"2.0"}},"extensionsUsed":["KHR_texture_basisu"],"x":"{tag}"}}"#)
    } else {
        format!(r#"{{"asset":{{"version":"2.0"}},"images":[{{"mimeType":"image/jpeg"}}],"x":"{tag}"}}"#)
    }
    .into_bytes();
    while js.len() % 4 != 0 {
        js.push(b' ');
    }
    let total = 12 + 8 + js.len();
    let mut out = Vec::new();
    out.extend_from_slice(b"glTF");
    out.extend_from_slice(&2u32.to_le_bytes());
    out.extend_from_slice(&(total as u32).to_le_bytes());
    out.extend_from_slice(&(js.len() as u32).to_le_bytes());
    out.extend_from_slice(&0x4E4F_534Au32.to_le_bytes());
    out.extend_from_slice(&js);
    out
}

fn insert_project(db: &Path, slug: &str, folder: &Path) {
    std::fs::create_dir_all(folder).unwrap();
    let manifest = std::fs::read_to_string(r"E:\Akunarch\projects\eryndor-clocktower-concept\project.akun.json")
        .expect("cần một project.akun.json mẫu để dựng dự án test");
    std::fs::write(folder.join("project.akun.json"), manifest).unwrap();
    let conn = open_akunarch_db_at(db).unwrap();
    let now = Utc::now().to_rfc3339();
    conn.execute(
        "INSERT INTO projects (slug, title, kind, folder_path, created_at, updated_at)
         VALUES (?1, ?1, 'clockwork', ?2, ?3, ?3)",
        params![slug, folder.to_string_lossy(), now],
    )
    .unwrap();
}

struct FakeStation {
    port: u16,
    stop: Arc<AtomicBool>,
    handle: Option<std::thread::JoinHandle<()>>,
    paths: Arc<Mutex<Vec<String>>>,
}

impl Drop for FakeStation {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::SeqCst);
        if let Some(h) = self.handle.take() {
            let _ = h.join();
        }
    }
}

/// Trạm mây giả: KTX2 (`POST /selorson/ktx2`, `status`, `download`) + `POST /selorson/shutdown` (tạo tệp đánh dấu).
fn spawn_fake_station(shutdown_marker: PathBuf) -> FakeStation {
    let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let port = listener.local_addr().unwrap().port();
    listener.set_nonblocking(true).unwrap();
    let stop = Arc::new(AtomicBool::new(false));
    let paths: Arc<Mutex<Vec<String>>> = Default::default();
    let (stop2, paths2) = (stop.clone(), paths.clone());
    let handle = std::thread::spawn(move || {
        while !stop2.load(Ordering::SeqCst) {
            let (mut s, _) = match listener.accept() {
                Ok(x) => x,
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                    std::thread::sleep(Duration::from_millis(10));
                    continue;
                }
                Err(_) => break,
            };
            s.set_nonblocking(false).ok();
            s.set_read_timeout(Some(Duration::from_secs(3))).ok();
            let mut buf = Vec::new();
            let mut chunk = [0u8; 8192];
            loop {
                match s.read(&mut chunk) {
                    Ok(0) | Err(_) => break,
                    Ok(n) => {
                        buf.extend_from_slice(&chunk[..n]);
                        let text = String::from_utf8_lossy(&buf).to_string();
                        if let Some(h) = text.find("\r\n\r\n") {
                            let clen = text[..h]
                                .lines()
                                .find_map(|l| {
                                    let (k, v) = l.split_once(':')?;
                                    k.trim().eq_ignore_ascii_case("content-length").then(|| v.trim().parse::<usize>().ok())?
                                })
                                .unwrap_or(0);
                            if buf.len() >= h + 4 + clen {
                                break;
                            }
                        }
                    }
                }
            }
            let text = String::from_utf8_lossy(&buf).to_string();
            let line = text.lines().next().unwrap_or("").to_string();
            let mut it = line.split_whitespace();
            let (method, path) = (it.next().unwrap_or("").to_string(), it.next().unwrap_or("").to_string());
            paths2.lock().unwrap().push(format!("{method} {path}"));
            let respond = |s: &mut std::net::TcpStream, code: &str, ctype: &str, body: &[u8]| {
                let head = format!(
                    "HTTP/1.1 {code}\r\nContent-Type: {ctype}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                    body.len()
                );
                let _ = s.write_all(head.as_bytes());
                let _ = s.write_all(body);
            };
            if !text.to_ascii_lowercase().contains(&format!("authorization: bearer {TOKEN}")) {
                respond(&mut s, "401 Unauthorized", "application/json", br#"{"error":"unauthorized"}"#);
                continue;
            }
            if method == "POST" && path.starts_with("/selorson/ktx2") {
                respond(&mut s, "202 Accepted", "application/json", br#"{"ok":true,"job_id":"abc123","status":"queued"}"#);
            } else if method == "GET" && path == "/selorson/ktx2/abc123/status" {
                respond(&mut s, "200 OK", "application/json", br#"{"ok":true,"status":"succeeded"}"#);
            } else if method == "GET" && path == "/selorson/ktx2/abc123/download" {
                respond(&mut s, "200 OK", "model/gltf-binary", &make_glb(true, "compressed"));
            } else if method == "POST" && path == "/selorson/shutdown" {
                let _ = std::fs::write(&shutdown_marker, "1");
                respond(&mut s, "200 OK", "application/json", br#"{"ok":true,"status":"shutting_down"}"#);
            } else {
                respond(&mut s, "404 Not Found", "application/json", b"{}");
            }
        }
    });
    FakeStation { port, stop, handle: Some(handle), paths }
}

async fn wait_until(timeout: Duration, f: impl Fn() -> bool) -> bool {
    let t0 = Instant::now();
    while t0.elapsed() < timeout {
        if f() {
            return true;
        }
        tokio::time::sleep(Duration::from_millis(50)).await;
    }
    f()
}

fn set_remote_ssh(db: &Path) {
    let conn = open_akunarch_db_at(db).unwrap();
    save_comfy_cloud_config(
        &conn,
        SaveComfyCloudConfigInput {
            target: Some("remote".to_string()),
            connect_mode: Some("ssh".to_string()),
            // 1 tệp KTX2 theo số đo thật ~3,5 CU trên L4, vượt trần mặc định 2 CU; test luồng chứ không test trần.
            budget_cu: Some(10.0),
            ..Default::default()
        },
    )
    .unwrap();
}

#[test]
fn part_c_01_cloud_settings_serde_defaults_bounds_and_manual_paste_switch() {
    let legacy: ComfyCloudConfig = serde_json::from_str(
        r#"{"target":"remote","remote_url":"","has_token":false,"token_preview":"","auto_shutdown":true}"#,
    )
    .unwrap();
    assert_eq!(legacy.connect_mode, "ssh");
    assert_eq!(legacy.gpus, vec!["L4", "G4"]);
    assert_eq!(legacy.budget_cu, 2.0);
    assert_eq!(legacy.keep_alive_min, 0);
    assert!(legacy.require_drive);
    assert_eq!(legacy.drive_consent_timeout_min, 5);

    let conn = rusqlite::Connection::open_in_memory().unwrap();
    crate::db::init_schema(&conn).unwrap();
    let def = get_comfy_cloud_config_for_test(&conn);
    assert_eq!(def.connect_mode, "ssh");

    let bad = |input: SaveComfyCloudConfigInput| save_comfy_cloud_config(&conn, input).is_err();
    assert!(bad(SaveComfyCloudConfigInput { keep_alive_min: Some(15), ..Default::default() }));
    assert!(bad(SaveComfyCloudConfigInput { gpus: Some(vec!["T4".into()]), ..Default::default() }));
    assert!(bad(SaveComfyCloudConfigInput { gpus: Some(vec![]), ..Default::default() }));
    assert!(bad(SaveComfyCloudConfigInput { budget_cu: Some(0.0), ..Default::default() }));
    assert!(bad(SaveComfyCloudConfigInput { budget_cu: Some(f64::NAN), ..Default::default() }));
    assert!(bad(SaveComfyCloudConfigInput { drive_consent_timeout_min: Some(0), ..Default::default() }));
    assert!(bad(SaveComfyCloudConfigInput { connect_mode: Some("wsl".into()), ..Default::default() }));
    assert!(bad(SaveComfyCloudConfigInput { python_path: Some(r"Z:\khong\co\python.exe".into()), ..Default::default() }));

    // SSH tự động: bật Mây không cần URL.
    let ssh = save_comfy_cloud_config(
        &conn,
        SaveComfyCloudConfigInput {
            target: Some("remote".into()),
            gpus: Some(vec!["g4".into(), "L4".into(), "G4".into()]),
            budget_cu: Some(1.5),
            keep_alive_min: Some(10),
            require_drive: Some(false),
            ..Default::default()
        },
    )
    .unwrap();
    assert_eq!(ssh.target, "remote");
    assert_eq!(ssh.connect_mode, "ssh");
    assert_eq!(ssh.gpus, vec!["G4", "L4"]);
    assert_eq!((ssh.budget_cu, ssh.keep_alive_min, ssh.require_drive), (1.5, 10, false));

    // Dán URL#Token = chọn đường dán tay; chọn lại SSH thì giữ URL đã lưu.
    let manual = save_comfy_cloud_config(
        &conn,
        SaveComfyCloudConfigInput {
            connection_input: Some(format!("https://a-b.trycloudflare.com#{TOKEN}")),
            ..Default::default()
        },
    )
    .unwrap();
    assert_eq!(manual.connect_mode, "manual");
    assert!(manual.has_token);
    let back = save_comfy_cloud_config(
        &conn,
        SaveComfyCloudConfigInput { connect_mode: Some("ssh".into()), ..Default::default() },
    )
    .unwrap();
    assert_eq!(back.connect_mode, "ssh");
    assert_eq!(back.remote_url, "https://a-b.trycloudflare.com");
    assert!(!format!("{back:?}").contains(TOKEN));
}

fn get_comfy_cloud_config_for_test(conn: &rusqlite::Connection) -> ComfyCloudConfig {
    crate::gpu_queue::get_comfy_cloud_config(conn)
}

#[tokio::test]
async fn part_c_02_remote_lane_only_runs_ticked_jobs_and_waits_for_ssh_ready() {
    let dir = tmp_dir("gate");
    let db = dir.join("akunarch.db");
    set_remote_ssh(&db);
    let wf = dir.join("wf.api.json");
    std::fs::write(&wf, r#"{"3":{"class_type":"KSampler","inputs":{"seed":1}}}"#).unwrap();
    let queue = GpuJobQueue::new_detached_for_test(db.clone());
    let job = queue
        .enqueue(EnqueueGpuJobInput {
            project_id: None,
            worker_kind: "comfyui".into(),
            payload: json!({ "mode": "comfy_workflow", "workflow": wf.to_string_lossy(), "prefix": "p" }),
        })
        .unwrap();
    assert_eq!(job.payload["target"], "remote", "Mây đang bật thì việc comfy_workflow vào Làn Colab");

    // Chưa tick → không chạy.
    assert!(!queue.try_process_next_remote_job().await);
    assert_eq!(queue.get_job(job.id).unwrap().status, "queued");

    // Đã tick nhưng cầu nối SSH chưa `ready` → vẫn chờ, không đánh lỗi việc.
    queue.approve_remote_jobs(&[job.id]);
    assert!(!queue.try_process_next_remote_job().await);
    assert_eq!(queue.get_job(job.id).unwrap().status, "queued");
    assert_eq!(queue.cloud().approved_ids(), vec![job.id]);

    // Anh hủy việc đã tick → không còn giữ máy mây vì việc đó.
    queue.cancel_job(job.id).unwrap();
    assert!(!queue.try_process_next_remote_job().await);
    assert!(!queue.cloud().has_pending_work());
    let _ = std::fs::remove_dir_all(&dir);
}

#[tokio::test]
async fn part_c_03_preview_checks_ingredients_budget_target_and_ktx2_paths() {
    let dir = tmp_dir("preview");
    let db = dir.join("akunarch.db");
    set_remote_ssh(&db);
    let projects = dir.join("projects");
    let wf = dir.join("wf.api.json");
    std::fs::write(&wf, r#"{"3":{"class_type":"KSampler","inputs":{"seed":1}}}"#).unwrap();
    let img = dir.join("part.png");
    std::fs::write(&img, b"png").unwrap();
    let queue = GpuJobQueue::new_detached_for_test(db.clone());
    let enq = |image: &Path| {
        queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({ "mode": "comfy_workflow", "workflow": wf.to_string_lossy(), "image": image.to_string_lossy(), "prefix": "gate" }),
            })
            .unwrap()
    };
    let good = enq(&img);
    let missing = enq(&dir.join("khong_co.png"));
    let bridge = CloudBridge::new(queue.clone());
    bridge.set_overrides(CloudBridgeOverrides { projects_root: Some(projects.clone()), state_dir: Some(dir.join("st")), ..Default::default() });

    let pv = bridge
        .push(CloudPushRequest { job_ids: vec![good.id], dry_run: true, ..Default::default() })
        .await
        .unwrap();
    assert!(pv.can_push, "{:?}", pv.block_reason);
    assert_eq!(pv.estimate.bundle_mode, "trellis2");
    assert!((pv.estimate.total_min - 3.54).abs() < 0.01);
    assert_eq!(pv.items[0].path, img.to_string_lossy());

    let pv2 = bridge
        .push(CloudPushRequest { job_ids: vec![good.id, missing.id], dry_run: true, ..Default::default() })
        .await
        .unwrap();
    assert!(!pv2.can_push);
    assert!(pv2.items[1].issue.as_deref().unwrap().contains("ảnh"));
    assert!(bridge.push(CloudPushRequest { job_ids: vec![good.id, missing.id], ..Default::default() }).await.is_err());

    // Vượt trần mỗi lượt → khóa nút đẩy.
    {
        let conn = open_akunarch_db_at(&db).unwrap();
        save_comfy_cloud_config(&conn, SaveComfyCloudConfigInput { budget_cu: Some(0.1), ..Default::default() }).unwrap();
    }
    let pv3 = bridge.push(CloudPushRequest { job_ids: vec![good.id], dry_run: true, ..Default::default() }).await.unwrap();
    assert!(!pv3.can_push && pv3.block_reason.unwrap().contains("vượt trần"));

    // KTX2: ngoài kho dự án / trong parts/ / đã là KTX2 → từ chối; bản JPEG hợp lệ → nhận.
    let clock = projects.join("p1").join("clockwork");
    std::fs::create_dir_all(clock.join("parts")).unwrap();
    std::fs::write(clock.join("p1.glb"), make_glb(false, "a")).unwrap();
    std::fs::write(clock.join("done.glb"), make_glb(true, "b")).unwrap();
    std::fs::write(clock.join("parts").join("x.glb"), make_glb(false, "c")).unwrap();
    std::fs::write(dir.join("outside.glb"), make_glb(false, "d")).unwrap();
    let root = projects.clone();
    assert!(ktx2_path_issue(&clock.join("p1.glb"), &root, false).is_none());
    assert!(ktx2_path_issue(&clock.join("done.glb"), &root, false).unwrap().contains("KTX2"));
    assert!(ktx2_path_issue(&clock.join("parts").join("x.glb"), &root, false).unwrap().contains("parts"));
    assert!(ktx2_path_issue(&dir.join("outside.glb"), &root, false).unwrap().contains("ngoài"));
    let cands = list_ktx2_candidates(&projects.join("p1"));
    assert_eq!(cands.len(), 2, "chỉ liệt kê bản chạy trong clockwork/, bỏ parts/");
    assert_eq!(cands.iter().find(|c| c.rel_path.ends_with("done.glb")).unwrap().uses_ktx2, Some(true));

    // Đang chọn Máy nhà → không cho đẩy.
    {
        let conn = open_akunarch_db_at(&db).unwrap();
        save_comfy_cloud_config(&conn, SaveComfyCloudConfigInput { target: Some("local".into()), budget_cu: Some(2.0), ..Default::default() }).unwrap();
    }
    let pv4 = bridge
        .push(CloudPushRequest { ktx2_paths: vec![clock.join("p1.glb").to_string_lossy().to_string()], dry_run: true, ..Default::default() })
        .await
        .unwrap();
    assert!(!pv4.can_push && pv4.block_reason.unwrap().contains("Máy nhà"));
    let _ = std::fs::remove_dir_all(&dir);
}

#[tokio::test]
async fn part_c_04_review_gate_attach_to_parts_and_recast_with_new_image_and_seed() {
    let dir = tmp_dir("review");
    let db = dir.join("akunarch.db");
    set_remote_ssh(&db);
    let folder = dir.join("projects").join("demo");
    insert_project(&db, "demo", &folder);
    let wf = dir.join("wf.api.json");
    std::fs::write(
        &wf,
        r#"{"3":{"class_type":"KSampler","inputs":{"seed":1}},"12":{"class_type":"KSampler","inputs":{"seed":2}},"122":{"class_type":"LoadImage","inputs":{"image":"x.png"}}}"#,
    )
    .unwrap();
    let queue = GpuJobQueue::new_detached_for_test(db.clone());
    let make_done = |prefix: &str, review: &str| {
        let row = queue
            .enqueue(EnqueueGpuJobInput {
                project_id: None,
                worker_kind: "comfyui".into(),
                payload: json!({ "mode": "comfy_workflow", "workflow": wf.to_string_lossy(), "prefix": prefix, "project_slug": "demo", "set": ["3.seed=1", "99.steps=4"] }),
            })
            .unwrap();
        let out = folder.join("comfy").join(format!("{prefix}_00001.glb"));
        std::fs::create_dir_all(out.parent().unwrap()).unwrap();
        std::fs::write(&out, make_glb(false, prefix)).unwrap();
        let mut payload = row.payload.clone();
        payload["cloud_review"] = json!(review);
        let conn = open_akunarch_db_at(&db).unwrap();
        conn.execute(
            "UPDATE gpu_jobs SET status = 'completed', output_path = ?2, payload_json = ?3 WHERE id = ?1",
            params![row.id, out.to_string_lossy(), payload.to_string()],
        )
        .unwrap();
        row.id
    };

    // Chưa xong thì không gắn được.
    let queued = queue
        .enqueue(EnqueueGpuJobInput {
            project_id: None,
            worker_kind: "comfyui".into(),
            payload: json!({ "mode": "comfy_workflow", "workflow": wf.to_string_lossy(), "project_slug": "demo" }),
        })
        .unwrap();
    assert!(queue.approve_cloud_result(queued.id, None, false).is_err());

    let a = make_done("gate_arch", "pending");
    let res = queue.approve_cloud_result(a, None, false).unwrap();
    let part = folder.join("parts").join("gate_arch.glb");
    assert_eq!(Path::new(&res.part_path), part);
    assert!(part.is_file());
    assert_eq!(res.job.payload["cloud_review"], "approved");
    assert!(queue.approve_cloud_result(a, None, false).unwrap_err().contains("đã gắn"));

    // Trùng tên: không ghi đè khi chưa xác nhận; xác nhận thì bản cũ cất vào parts/_history/.
    let b = make_done("gate_arch", "pending");
    assert!(queue.approve_cloud_result(b, None, false).unwrap_err().contains("ghi đè"));
    let res_b = queue.approve_cloud_result(b, None, true).unwrap();
    assert!(Path::new(res_b.archived_previous.as_deref().unwrap()).is_file());
    assert_eq!(std::fs::read(&part).unwrap(), make_glb(false, "gate_arch"));

    // Đúc lại: ảnh mới + seed mới cho mọi KSampler, giữ các `set` khác; bản cũ đánh dấu rejected.
    let c = make_done("pillar", "pending");
    let new_img = dir.join("pillar_v2.png");
    std::fs::write(&new_img, b"png").unwrap();
    assert!(queue.recast_cloud_result(c, Some(dir.join("khong.png").to_string_lossy().to_string()), None).is_err());
    let re = queue
        .recast_cloud_result(c, Some(new_img.to_string_lossy().to_string()), Some(777))
        .unwrap();
    assert_eq!(re.status, "queued");
    assert_eq!(re.payload["image"], new_img.to_string_lossy().as_ref());
    assert_eq!(re.payload["recast_of"], c);
    let sets: Vec<String> = re.payload["set"].as_array().unwrap().iter().map(|v| v.as_str().unwrap().to_string()).collect();
    assert_eq!(sets, vec!["99.steps=4", "3.seed=777", "12.seed=777"]);
    assert!(re.payload.get("cloud_review").is_none());
    assert_eq!(queue.get_job(c).unwrap().payload["cloud_review"], "rejected");
    assert!(!queue.cloud().is_approved(re.id), "việc đúc lại chờ anh tick đẩy, không tự chạy");
    assert!(queue.approve_cloud_result(c, None, false).is_err());
    let _ = std::fs::remove_dir_all(&dir);
}

#[tokio::test]
async fn part_c_05_ktx2_keeps_jpeg_in_master_and_archives_stale_master() {
    let dir = tmp_dir("ktx2");
    let marker = dir.join("shutdown.flag");
    let st = spawn_fake_station(marker.clone());
    let ep = ResolvedRemoteEndpoint {
        parsed: parse_remote_comfy_url(&format!("http://127.0.0.1:{}", st.port)).unwrap(),
        bearer_token: Some(TOKEN.to_string()),
        auto_shutdown: true,
    };
    let clock = dir.join("clockwork");
    std::fs::create_dir_all(clock.join("_master")).unwrap();
    let runtime = clock.join("tower.glb");
    let original = make_glb(false, "fresh");
    std::fs::write(&runtime, &original).unwrap();
    // `_master` cũ khác nội dung → phải chuyển sang history, không ghi đè.
    std::fs::write(clock.join("_master").join("tower.glb"), make_glb(false, "stale")).unwrap();

    let (before, after) = compress_glb_via_cloud(&ep, &runtime, Duration::from_millis(20), |_| {}).await.unwrap();
    assert_eq!(before, original.len() as u64);
    assert!(after > 0);
    assert_eq!(glb_uses_ktx2_basisu(&runtime), Some(true), "bản chạy là KTX2");
    assert_eq!(std::fs::read(clock.join("_master").join("tower.glb")).unwrap(), original, "bản JPEG giữ ở _master/");
    let hist: Vec<_> = std::fs::read_dir(clock.join("_master").join("history")).unwrap().flatten().collect();
    assert_eq!(hist.len(), 1, "_master cũ được cất vào history");
    assert!(std::fs::read_dir(&clock).unwrap().flatten().all(|e| !e.file_name().to_string_lossy().ends_with(".part")));

    // Đã là KTX2 → không nén lại, không đụng tệp.
    assert!(compress_glb_via_cloud(&ep, &runtime, Duration::from_millis(20), |_| {}).await.is_err());
    // Sai khóa → trạm từ chối, bản chạy giữ nguyên.
    std::fs::write(&runtime, &original).unwrap();
    let bad_ep = ResolvedRemoteEndpoint { bearer_token: Some("f".repeat(64)), ..ep.clone() };
    assert!(compress_glb_via_cloud(&bad_ep, &runtime, Duration::from_millis(20), |_| {}).await.is_err());
    assert_eq!(std::fs::read(&runtime).unwrap(), original);
    drop(st);
    let _ = std::fs::remove_dir_all(&dir);
}

struct BridgeRig {
    dir: PathBuf,
    db: PathBuf,
    queue: GpuJobQueue,
    bridge: Arc<CloudBridge>,
    events: Arc<Mutex<Vec<String>>>,
    station: FakeStation,
    projects: PathBuf,
}

fn bridge_rig(tag: &str, scenario: &str) -> BridgeRig {
    let dir = tmp_dir(tag);
    let db = dir.join("akunarch.db");
    set_remote_ssh(&db);
    let station = spawn_fake_station(dir.join("shutdown.flag"));
    let script = dir.join("mock_bridge.py");
    std::fs::write(&script, MOCK_BRIDGE).unwrap();
    let queue = GpuJobQueue::new_detached_for_test(db.clone());
    let bridge = CloudBridge::new(queue.clone());
    let projects = dir.join("projects");
    bridge.set_overrides(CloudBridgeOverrides {
        state_dir: Some(dir.join("state")),
        python_exe: Some(python_exe()),
        bridge_script: Some(script),
        colab_exe: None,
        projects_root: Some(projects.clone()),
        local_port: Some(18999),
        stop_grace_ms: Some(3000),
        ktx2_poll_ms: Some(30),
        extra_env: vec![
            ("MOCK_SCENARIO".into(), scenario.into()),
            ("MOCK_CONN_LINE".into(), format!("http://127.0.0.1:{}#{TOKEN}", station.port)),
            ("MOCK_SHUTDOWN_MARKER".into(), dir.join("shutdown.flag").to_string_lossy().to_string()),
            ("MOCK_ARGS_FILE".into(), dir.join("args.json").to_string_lossy().to_string()),
            ("MOCK_DOWN_MARKER".into(), dir.join("down.flag").to_string_lossy().to_string()),
        ],
    });
    let events: Arc<Mutex<Vec<String>>> = Default::default();
    let ev2 = events.clone();
    bridge.set_progress_notifier(Box::new(move |p| {
        ev2.lock().unwrap().push(serde_json::to_string(&p).unwrap());
    }));
    BridgeRig { dir, db, queue, bridge, events, station, projects }
}

fn jpeg_glb_in(projects: &Path, name: &str) -> String {
    let clock = projects.join("p1").join("clockwork");
    std::fs::create_dir_all(&clock).unwrap();
    let p = clock.join(name);
    std::fs::write(&p, make_glb(false, name)).unwrap();
    p.to_string_lossy().to_string()
}

#[tokio::test]
async fn part_c_06_ssh_bridge_ktx2_push_ready_runs_then_releases_and_never_leaks_token() {
    let rig = bridge_rig("ready", "ready");
    let glb = jpeg_glb_in(&rig.projects, "tower.glb");
    let original = std::fs::read(&glb).unwrap();
    let pv = rig
        .bridge
        .push(CloudPushRequest { ktx2_paths: vec![glb.clone()], ..Default::default() })
        .await
        .unwrap();
    assert_eq!(pv.estimate.bundle_mode, "ktx2_batch");
    let ok = wait_until(Duration::from_secs(40), || rig.bridge.progress_snapshot().step == "released").await;
    let snap = rig.bridge.progress_snapshot();
    assert!(ok, "chưa trả máy: {snap:?}");
    assert!(!snap.active);
    assert_eq!(snap.cu_spent, Some(0.05));
    assert_eq!(snap.remaining_sessions, Some(0));
    assert_eq!(snap.ktx2_items[0].status, "done", "{:?}", snap.ktx2_items);
    assert_eq!(glb_uses_ktx2_basisu(Path::new(&glb)), Some(true));
    let master = Path::new(&glb).parent().unwrap().join("_master").join("tower.glb");
    assert_eq!(std::fs::read(master).unwrap(), original, "bản JPEG không bị đè");
    assert!(rig.station.paths.lock().unwrap().iter().any(|p| p == "POST /selorson/shutdown"));
    assert!(!rig.dir.join("state").join("conn.txt").exists(), "conn.txt phải bị xóa");
    assert!(rig.queue.cloud().ephemeral().is_none());

    let args: Vec<String> = serde_json::from_str(&std::fs::read_to_string(rig.dir.join("args.json")).unwrap()).unwrap();
    let joined = args.join(" ");
    for want in ["up", "--owner akunarch", "--mode ktx2_batch", "--gpus L4,G4", "--events", "--idle-min 15", "--drive-consent-timeout-min 5"] {
        assert!(joined.contains(want), "thiếu '{want}' trong lệnh cầu nối: {joined}");
    }
    assert!(!joined.contains("--skip-drivemount"), "không bao giờ tự bỏ qua Drive");
    let all = rig.events.lock().unwrap().join("\n");
    assert!(all.contains("drive_mounted") || all.contains("Google Drive"));
    assert!(!all.contains(TOKEN), "token không được ra sự kiện/giao diện");
    assert!(!String::from_utf8_lossy(&std::fs::read(&rig.db).unwrap()).contains(TOKEN), "token không được vào akunarch.db");
    let _ = std::fs::remove_dir_all(&rig.dir);
}

#[tokio::test]
async fn part_c_07_no_gpu_and_drive_timeout_ask_author_and_skip_drive_only_when_chosen() {
    let rig = bridge_rig("nogpu", "no_gpu");
    let glb = jpeg_glb_in(&rig.projects, "a.glb");
    rig.bridge.push(CloudPushRequest { ktx2_paths: vec![glb.clone()], ..Default::default() }).await.unwrap();
    assert!(wait_until(Duration::from_secs(20), || rig.bridge.progress_snapshot().step == "no_gpu").await);
    let s = rig.bridge.progress_snapshot();
    assert_eq!(s.action_required.as_deref(), Some("no_gpu"));
    assert_eq!(s.tried_gpus, vec!["L4", "G4"]);
    assert_eq!(s.last_ktx2_paths, vec![glb.clone()], "giữ lựa chọn để anh bấm Thử lại");
    assert_eq!(glb_uses_ktx2_basisu(Path::new(&glb)), Some(false));
    let _ = std::fs::remove_dir_all(&rig.dir);

    let rig = bridge_rig("drive", "drive_timeout");
    let glb = jpeg_glb_in(&rig.projects, "b.glb");
    rig.bridge.push(CloudPushRequest { ktx2_paths: vec![glb.clone()], ..Default::default() }).await.unwrap();
    assert!(wait_until(Duration::from_secs(20), || rig.bridge.progress_snapshot().step == "drive_consent_timeout").await);
    let s = rig.bridge.progress_snapshot();
    assert_eq!(s.action_required.as_deref(), Some("drive_consent_timeout"));
    assert!(s.drive_consent_url.is_none());
    let all = rig.events.lock().unwrap().join("\n");
    assert!(all.contains("https://accounts.google.com/o/oauth2/auth?x=1\""), "link cho phép Drive bỏ #fragment");
    let args = std::fs::read_to_string(rig.dir.join("args.json")).unwrap();
    assert!(!args.contains("--skip-drivemount"));
    // Anh chọn "Chạy không lưu Drive" → lượt sau mới có cờ.
    rig.bridge
        .push(CloudPushRequest { ktx2_paths: vec![glb], skip_drive_once: true, ..Default::default() })
        .await
        .unwrap();
    assert!(wait_until(Duration::from_secs(20), || {
        std::fs::read_to_string(rig.dir.join("args.json")).is_ok_and(|a| a.contains("--skip-drivemount"))
    })
    .await);
    let _ = rig.bridge.stop_and_release("test_cleanup").await;
    let _ = std::fs::remove_dir_all(&rig.dir);
}

#[tokio::test]
async fn part_c_07b_drive_ack_button_unblocks_bridge_and_bridge_log_is_redacted() {
    let rig = bridge_rig("driveack", "drive_ack");
    assert!(rig.bridge.ack_drive_consent().is_err(), "chưa có bước xin quyền thì không được tạo tệp báo");
    let glb = jpeg_glb_in(&rig.projects, "c.glb");
    rig.bridge.push(CloudPushRequest { ktx2_paths: vec![glb], ..Default::default() }).await.unwrap();
    assert!(wait_until(Duration::from_secs(20), || rig.bridge.progress_snapshot().step == "drive_consent_required").await);
    let s = rig.bridge.progress_snapshot();
    assert!(s.message.contains("anh@example.com"), "nhắc đúng tài khoản: {}", s.message);
    assert!(s.drive_consent_url.is_some());
    rig.bridge.ack_drive_consent().unwrap();
    let ok = wait_until(Duration::from_secs(40), || rig.bridge.progress_snapshot().step == "released").await;
    assert!(ok, "bấm báo xong mà cầu nối chưa chạy tiếp: {:?}", rig.bridge.progress_snapshot());

    let args = std::fs::read_to_string(rig.dir.join("args.json")).unwrap();
    assert!(args.contains("--drive-ack-file") && args.contains(DRIVE_ACK_FILE), "{args}");
    let log = std::fs::read_to_string(rig.dir.join("state").join(BRIDGE_LOG_FILE)).unwrap();
    for want in ["=== up --mode ktx2_batch", "[stdout]", "[stderr] stderr noi Bearer [REDACTED]", "drive_consent_required", "ACK_SEEN", "released"] {
        assert!(log.contains(want), "bridge.log thiếu '{want}':\n{log}");
    }
    assert!(!log.contains(TOKEN), "bridge.log không được lộ token");
    let _ = std::fs::remove_dir_all(&rig.dir);
}

#[test]
fn bridge_log_rotates_over_2mb_and_redacts_bearer() {
    let dir = tmp_dir("bridgelog");
    let p = dir.join(BRIDGE_LOG_FILE);
    std::fs::write(&p, vec![b'x'; (BRIDGE_LOG_MAX_BYTES + 1) as usize]).unwrap();
    rotate_bridge_log(&p);
    assert!(!p.exists() && dir.join("bridge.log.1").exists());
    append_bridge_log(&p, "stderr", &format!("loi Bearer {TOKEN}\n"));
    append_bridge_log(&p, "stdout", "   \n");
    let s = std::fs::read_to_string(&p).unwrap();
    assert_eq!(s.lines().count(), 1, "dòng trống không ghi");
    assert!(s.contains("[stderr] loi Bearer [REDACTED]") && !s.contains(TOKEN));
    let _ = std::fs::remove_dir_all(&dir);
}

#[tokio::test]
async fn part_c_08_filmforge_holding_lock_queues_and_stop_never_touches_its_machine() {
    let rig = bridge_rig("locked", "ready");
    let state = rig.dir.join("state");
    std::fs::create_dir_all(&state).unwrap();
    let lock_path = state.join("session.lock");
    std::fs::write(
        &lock_path,
        json!({ "owner": "filmforge", "pid": std::process::id(), "mode": "video_h3_seedvr2" }).to_string(),
    )
    .unwrap();
    let glb = jpeg_glb_in(&rig.projects, "c.glb");
    let pv = rig.bridge.push(CloudPushRequest { ktx2_paths: vec![glb], dry_run: true, ..Default::default() }).await.unwrap();
    assert_eq!(pv.lock_owner_other.as_deref(), Some("filmforge"));
    rig.bridge.push(CloudPushRequest { ktx2_paths: pv.items.iter().map(|i| i.path.clone()).collect(), ..Default::default() }).await.unwrap();
    assert!(wait_until(Duration::from_secs(10), || rig.bridge.progress_snapshot().step == "waiting_other_app").await);
    assert!(rig.bridge.progress_snapshot().message.contains("filmforge"));
    assert!(!rig.dir.join("args.json").exists(), "chưa được bật cầu nối khi FilmForge giữ mây");

    // Đẩy thêm lúc đang chờ: gom vào lượt (không thay lượt cũ); tệp đã xếp nén thì báo trùng.
    let glb2 = jpeg_glb_in(&rig.projects, "d.glb");
    rig.bridge.push(CloudPushRequest { ktx2_paths: vec![glb2.clone()], ..Default::default() }).await.unwrap();
    assert_eq!(rig.bridge.progress_snapshot().step, "waiting_other_app");
    let again = rig
        .bridge
        .push(CloudPushRequest { ktx2_paths: vec![pv.items[0].path.clone(), glb2], dry_run: true, ..Default::default() })
        .await
        .unwrap();
    assert!(again.items.iter().all(|i| i.issue.as_deref() == Some("Đang nén trên mây rồi")), "{:?}", again.items);

    // Đang có lượt mây: không cho đổi cách nối (làm mồ côi máy mây).
    assert!(rig
        .queue
        .save_cloud_config(SaveComfyCloudConfigInput { connect_mode: Some("manual".into()), ..Default::default() })
        .unwrap_err()
        .contains("Dừng"));

    let stop = rig.bridge.stop_and_release("user_cancel").await.unwrap();
    assert!(stop.message.contains("filmforge"), "{}", stop.message);
    assert!(lock_path.is_file(), "không xóa khóa đang sống của FilmForge");
    assert!(!rig.dir.join("down.flag").exists(), "không gọi down làm sập máy của FilmForge");
    tokio::time::sleep(Duration::from_millis(2500)).await;
    assert!(!rig.dir.join("args.json").exists(), "lượt đã hủy không được bật cầu nối sau đó");
    let _ = std::fs::remove_dir_all(&rig.dir);
}

#[tokio::test]
async fn part_c_09_manual_paste_mode_pushes_directly_and_auto_shuts_down() {
    let dir = tmp_dir("manual");
    let db = dir.join("akunarch.db");
    let st = spawn_fake_station(dir.join("shutdown.flag"));
    {
        let conn = open_akunarch_db_at(&db).unwrap();
        save_comfy_cloud_config(
            &conn,
            SaveComfyCloudConfigInput {
                connection_input: Some(format!("http://127.0.0.1:{}#{TOKEN}", st.port)),
                target: Some("remote".into()),
                budget_cu: Some(10.0),
                ..Default::default()
            },
        )
        .unwrap();
    }
    let queue = GpuJobQueue::new_detached_for_test(db.clone());
    let bridge = CloudBridge::new(queue.clone());
    let projects = dir.join("projects");
    bridge.set_overrides(CloudBridgeOverrides {
        projects_root: Some(projects.clone()),
        ktx2_poll_ms: Some(30),
        state_dir: Some(dir.join("state")),
        ..Default::default()
    });
    let glb = jpeg_glb_in(&projects, "m.glb");
    bridge.push(CloudPushRequest { ktx2_paths: vec![glb.clone()], ..Default::default() }).await.unwrap();
    assert!(wait_until(Duration::from_secs(15), || dir.join("shutdown.flag").exists()).await, "dán tay + tự tắt: xong thì gửi shutdown");
    assert_eq!(glb_uses_ktx2_basisu(Path::new(&glb)), Some(true));
    assert!(!dir.join("state").join("args.json").exists());
    assert!(
        wait_until(Duration::from_secs(5), || !bridge.progress_snapshot().active).await,
        "dán tay: trả máy xong thì lượt phải khép, không kẹt 'đang chạy'"
    );
    assert_eq!(bridge.progress_snapshot().step, "released");
    drop(st);
    let _ = std::fs::remove_dir_all(&dir);
}
