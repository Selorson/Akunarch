//! Test `flycam.rs`: phạm vi/tên tệp, giải bản đặt hàng mẫu (Python thật), ô AI với CLI GIẢ (không gọi AI thật),
//! xuất nháp qua ffmpeg + chép sang dự án FilmForge tạm.

use super::*;

fn tmp(tag: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("akunarch_flycam_test_{tag}_{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn isolate_db() {
    // không đọc DB sống trong test: sổ bối cảnh thấy "không có DB" -> 0 món tự đặt
    std::env::set_var("AKUNARCH_DB_PATH", std::env::temp_dir().join("akunarch_flycam_khong_co.db"));
}

#[test]
fn scope_and_id_are_validated() {
    assert_eq!(validate_scope("world").unwrap(), "world");
    assert!(validate_scope("project:eryndor-clocktower-concept").is_ok());
    assert!(validate_scope("project:eryndor-clocktower-concept:mechanism").is_ok());
    assert!(validate_scope("project:../x").is_err());
    assert!(validate_scope("project:a:khac").is_err());
    assert!(validate_scope("trời").is_err());
    assert!(validate_id("thu-cong-thanh-pa1").is_ok());
    for bad in ["", "../x", "A", "a b", "a/b"] {
        assert!(validate_id(bad).is_err(), "{bad}");
    }
    let d = flycam_dir_in("project:pha", Path::new("E:/root"), Path::new("E:/projects")).unwrap();
    assert_eq!(d, Path::new("E:/projects").join("pha").join("flycam"));
    let w = flycam_dir_in("world", Path::new("E:/root"), Path::new("E:/projects")).unwrap();
    assert_eq!(w, Path::new("E:/root").join("world").join("flycam"));
}

#[tokio::test]
async fn solve_sample_order_saves_lists_loads_deletes() {
    isolate_db();
    let dir = tmp("solve");
    let payload = json!({"name": "Thử Rust", "prompt": "vòng ôm tháp 6 giây", "options": [{"recipe": "orbit", "subject": "e1a", "duration_sec": 6}]});
    let r = solve("world", &payload, true, Some("thu-rust"), Some(&dir)).await.unwrap();
    let res = r["results"].as_array().unwrap();
    assert_eq!(res.len(), 1);
    assert_eq!(res[0]["frames"].as_array().unwrap().len(), 144);
    assert_eq!(res[0]["report"]["hard_violations"], 0);
    let items = list_in(&dir);
    assert_eq!(items.len(), 1);
    assert_eq!(items[0]["id"], "thu-rust");
    assert_eq!(items[0]["recipe"], "orbit");
    let full = load_in(&dir, "thu-rust").unwrap();
    assert_eq!(full["schema"], "akunarch.flycam.v2");
    assert!(load_in(&dir, "../thu-rust").is_err());
    delete_in(&dir, "thu-rust").unwrap();
    assert!(list_in(&dir).is_empty());
    let _ = std::fs::remove_dir_all(&dir);
}

/// Biên dịch 1 exe giả đóng vai `claude`: lần 1 trả r1.json, các lần sau r2.json (đếm bằng tệp cạnh exe).
fn fake_claude(dir: &Path, r1: &Value, r2: &Value) -> Option<PathBuf> {
    let wrap = |v: &Value| json!({"type": "result", "subtype": "success", "is_error": false, "result": "", "structured_output": v}).to_string();
    std::fs::write(dir.join("r1.json"), wrap(r1)).unwrap();
    std::fs::write(dir.join("r2.json"), wrap(r2)).unwrap();
    let src = dir.join("fake.rs");
    std::fs::write(
        &src,
        concat!(
            "use std::io::Read;\n",
            "fn main() {\n",
            "    let exe = std::env::current_exe().unwrap();\n",
            "    let d = exe.parent().unwrap();\n",
            "    let mut sink = String::new();\n",
            "    let _ = std::io::stdin().read_to_string(&mut sink);\n",
            "    let n = d.join(\"n1\");\n",
            "    let f = if n.exists() { \"r2.json\" } else { std::fs::write(&n, b\"1\").unwrap(); \"r1.json\" };\n",
            "    print!(\"{}\", std::fs::read_to_string(d.join(f)).unwrap());\n",
            "}\n"
        ),
    )
    .unwrap();
    let exe = dir.join(if cfg!(windows) { "claude.exe" } else { "claude" });
    let ok = std::process::Command::new("rustc").arg("-O").arg(&src).arg("-o").arg(&exe).status().map(|s| s.success()).unwrap_or(false);
    ok.then_some(exe)
}

#[tokio::test]
async fn ai_plan_asks_again_once_with_violations_using_fake_cli() {
    isolate_db();
    let dir = tmp("ai");
    let bad = json!({"options": [{"recipe": "orbit", "subject": "khong_co_cho_nay", "duration_sec": 6}]});
    let good = json!({"options": [
        {"recipe": "orbit", "subject": "e1a", "duration_sec": 6, "title": "Vòng ôm"},
        {"recipe": "low_giant", "subject": "e1a", "duration_sec": 6},
        {"recipe": "symmetric_push", "subject": "e1a", "duration_sec": 6}]});
    let Some(exe) = fake_claude(&dir, &bad, &good) else {
        eprintln!("bỏ qua: không có rustc để dựng CLI giả");
        return;
    };
    let mgr = AiCliManager::new();
    let req = AiPlanRequest {
        scope: "world".into(),
        text: "Vòng quanh tháp Eryndor".into(),
        seconds: 6.0,
        cli: "claude".into(),
        model: "sonnet".into(),
        effort: "medium".into(),
        current: None,
        cli_path: Some(exe.to_string_lossy().to_string()),
    };
    let stages = std::sync::Mutex::new(Vec::<String>::new());
    let out = ai_plan(&mgr, &req, |st, _| stages.lock().unwrap().push(st.to_string())).await.unwrap();
    assert_eq!(out["ai"]["asked_again"], true);
    assert!(out["ai"]["first_violations"][0].as_str().unwrap().contains("khong_co_cho_nay"));
    let res = out["results"].as_array().unwrap();
    assert_eq!(res.len(), 3);
    for r in res {
        assert_eq!(r["frames"].as_array().unwrap().len(), 144);
    }
    assert_eq!(*stages.lock().unwrap(), vec!["ai", "solve", "retry", "done"]);
    let _ = std::fs::remove_dir_all(&dir);
}

#[tokio::test]
async fn ai_plan_revise_keeps_pins_on_first_option() {
    isolate_db();
    let dir = tmp("revise");
    let one = json!({"options": [{"recipe": "orbit", "subject": "e1a", "duration_sec": 8, "params": {"elev_deg": 25}}]});
    let Some(exe) = fake_claude(&dir, &one, &one) else { return };
    let mgr = AiCliManager::new();
    let req = AiPlanRequest {
        scope: "world".into(),
        text: "cao lên chút đoạn giữa".into(),
        seconds: 8.0,
        cli: "claude".into(),
        model: "sonnet".into(),
        effort: "medium".into(),
        current: Some(json!({"order": {"recipe": "orbit", "subject": "e1a", "duration_sec": 8}, "pins": [{"u": 0.5, "pos": [430.0, -330.0, 80.0]}]})),
        cli_path: Some(exe.to_string_lossy().to_string()),
    };
    let out = ai_plan(&mgr, &req, |_, _| {}).await.unwrap();
    let wps = out["results"][0]["waypoints"].as_array().unwrap();
    let pinned: Vec<&Value> = wps.iter().filter(|w| w.get("pin").is_some_and(|p| !p.is_null())).collect();
    assert_eq!(pinned.len(), 1);
    assert_eq!(pinned[0]["pos"], json!([430.0, -330.0, 80.0]));
    let _ = std::fs::remove_dir_all(&dir);
}

#[tokio::test]
async fn ai_plan_rejects_codex_and_bad_input() {
    let mgr = AiCliManager::new();
    let mut req = AiPlanRequest { scope: "world".into(), text: "x".into(), seconds: 8.0, cli: "codex".into(), ..Default::default() };
    if crate::ai_cli::resolve_codex_cli().is_none() {
        assert!(ai_plan(&mgr, &req, |_, _| {}).await.unwrap_err().contains("chưa cài"));
    }
    req.cli = "claude".into();
    req.seconds = 0.5;
    assert!(ai_plan(&mgr, &req, |_, _| {}).await.unwrap_err().contains("Số giây"));
}

#[tokio::test]
async fn export_pipes_frames_to_mp4_and_copies_to_filmforge() {
    if !Path::new(&resolve_ffmpeg_bin()).is_file() {
        eprintln!("bỏ qua: không có ffmpeg");
        return;
    }
    let dir = tmp("export");
    let ff = tmp("ffroot");
    std::fs::create_dir_all(ff.join("thu-ff")).unwrap();
    std::fs::write(ff.join("thu-ff").join("project.json"), r#"{"name":"Dự án thử"}"#).unwrap();
    assert_eq!(filmforge_projects_in(&ff)[0]["name"], "Dự án thử");
    let (w, h, n) = (64u32, 36u32, 24u32);
    let sid = export_begin_in(ExportBegin { scope: "world".into(), id: "thu-xuat".into(), width: w, height: h, fps: 24, frames: n }, dir.join("thu-xuat")).unwrap();
    let frame: Vec<u8> = (0..w * h).flat_map(|i| [(i % 255) as u8, 80, 160, 255]).collect();
    for kind in ["beauty", "depth"] {
        let mut batch = Vec::new();
        for _ in 0..12 {
            batch.extend_from_slice(&frame);
        }
        assert_eq!(export_push(&sid, kind, &batch).await.unwrap(), 12);
        assert_eq!(export_push(&sid, kind, &batch).await.unwrap(), 24);
    }
    assert!(export_push(&sid, "beauty", &frame[..10]).await.unwrap_err().contains("lệch cỡ"));
    let cam = json!({"name": "Thử xuất", "depth_mapping": {"kind": "log", "near_m": 5.0, "far_m": 1500.0}, "camera": []});
    let rep = export_finish(&sid, cam, Some("thu-ff"), &ff).await.unwrap();
    assert_eq!(rep["beauty_frames"], 24);
    assert_eq!(rep["depth_frames"], 24);
    let dst = ff.join("thu-ff").join("source").join("akunarch").join("thu-xuat");
    for f in ["beauty.mp4", "depth.mp4", "camera.json"] {
        assert!(dst.join(f).is_file(), "{f}");
    }
    let cj: Value = serde_json::from_slice(&std::fs::read(dst.join("camera.json")).unwrap()).unwrap();
    assert_eq!(cj["schema"], EXPORT_SCHEMA);
    assert_eq!(cj["variant"], "draft");
    assert_eq!(cj["frames"], 24);
    assert!(export_finish("khong-co", json!({}), None, &ff).await.is_err());
    assert!(export_finish("x", json!({}), Some("../thoat"), &ff).await.is_err());
    let _ = std::fs::remove_dir_all(&dir);
    let _ = std::fs::remove_dir_all(&ff);
}
