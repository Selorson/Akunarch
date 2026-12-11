//! Đóng gói VN v2: zip chỉ chứa kịch bản + tệp nhỏ đã nén; clip và mô hình 3D phát theo cảnh (streamed).
use crate::scene_library::{scene_get, sha256_file, SceneItem, SceneKind};
use crate::vn_lint::{has_errors, lint_saved, VnSeverity};
use crate::vn_v2::{episode_get, series_dir, series_get, text_hash, VnEpisodeV2};
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::io::Write;
use std::path::{Path, PathBuf};
use zip::write::SimpleFileOptions;

/// Trần mô hình cho điện thoại sau meshopt + webp 2048 (ledger GĐ2: Pha 54,6 MB → 6,11 MB).
pub const MODEL_CAP_BYTES: u64 = 8 * 1024 * 1024;

type Tool<'a> = &'a (dyn Fn(&Path, &Path) -> Result<(), String> + Sync);

/// Công cụ nén (src, out). Bản thật gọi ffmpeg / gltf-transform; test thay bằng chép tệp.
pub struct PackTools<'a> {
    pub image_to_webp: Tool<'a>,
    pub audio_to_opus: Tool<'a>,
    pub glb_meshopt: Tool<'a>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct VnStreamed {
    pub scene_id: String,
    pub sha256: String,
    pub byte_size: u64,
    pub kind: SceneKind,
    /// Tệp trên máy để bước đẩy Selorson tải lên; không ghi vào manifest trong zip.
    pub file_path: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VnPackV2Result {
    pub zip_path: String,
    pub size_bytes: u64,
    pub streamed: Vec<VnStreamed>,
    pub warnings: Vec<String>,
}

#[derive(Serialize)]
struct PackedAsset {
    kind: SceneKind,
    path: String,
    byte_size: u64,
}

struct Packer<'a> {
    conn: &'a Connection,
    tools: &'a PackTools<'a>,
    cache: PathBuf,
    streamed_dir: PathBuf,
    /// đường dẫn trong zip → tệp trên máy
    files: BTreeMap<String, PathBuf>,
    assets: BTreeMap<String, PackedAsset>,
    streamed: Vec<VnStreamed>,
    legacy: HashMap<String, String>,
    warnings: Vec<String>,
}

fn ext_of(p: &Path) -> String {
    p.extension().and_then(|e| e.to_str()).unwrap_or("bin").to_lowercase()
}

fn is_image(ext: &str) -> bool {
    matches!(ext, "png" | "jpg" | "jpeg" | "webp")
}

impl Packer<'_> {
    /// Nén vào thư mục đệm theo sha256 (đóng gói lại không nén lại); `None` = giữ nguyên tệp.
    fn convert(&self, src: &Path, sha: &str, tool: Option<(Tool<'_>, &str)>) -> Result<(PathBuf, String), String> {
        let Some((tool, ext)) = tool else { return Ok((src.to_path_buf(), ext_of(src))) };
        let out = self.cache.join(format!("{sha}.{ext}"));
        if !out.is_file() {
            std::fs::create_dir_all(&self.cache).map_err(|e| e.to_string())?;
            let tmp = self.cache.join(format!("{sha}.tmp.{ext}"));
            tool(src, &tmp).and_then(|_| std::fs::rename(&tmp, &out).map_err(|e| e.to_string())).map_err(|e| {
                let _ = std::fs::remove_file(&tmp);
                format!("Không nén được {}: {e}", src.display())
            })?;
        }
        Ok((out, ext.to_string()))
    }

    fn add_scene(&mut self, id: &str) -> Result<(), String> {
        if self.assets.contains_key(id) || self.streamed.iter().any(|s| s.scene_id == id) {
            return Ok(());
        }
        let Some(it) = scene_get(self.conn, id)? else {
            self.warnings.push(format!("Mục kho '{id}' không còn, bỏ qua."));
            return Ok(());
        };
        let src = PathBuf::from(&it.file_path);
        let ext = ext_of(&src);
        match it.kind {
            SceneKind::Clip => self.stream(&it, src, it.sha256.clone(), it.byte_size),
            SceneKind::Overlay if !is_image(&ext) => self.stream(&it, src, it.sha256.clone(), it.byte_size),
            SceneKind::Model3d => {
                std::fs::create_dir_all(&self.streamed_dir).map_err(|e| e.to_string())?;
                let out = self.streamed_dir.join(format!("{}-{}.glb", it.id, &it.sha256[..it.sha256.len().min(12)]));
                if !out.is_file() {
                    let tmp = out.with_extension("tmp.glb");
                    (self.tools.glb_meshopt)(&src, &tmp)
                        .and_then(|_| std::fs::rename(&tmp, &out).map_err(|e| e.to_string()))
                        .map_err(|e| {
                            let _ = std::fs::remove_file(&tmp);
                            format!("Không nén meshopt được mô hình {}: {e}", it.id)
                        })?;
                }
                let (sha, size) = sha256_file(&out)?;
                if size > MODEL_CAP_BYTES {
                    self.warnings.push(format!(
                        "Mô hình {} sau nén còn {:.1} MB, quá trần {} MB cho điện thoại.",
                        it.id,
                        size as f64 / 1_048_576.0,
                        MODEL_CAP_BYTES / 1_048_576
                    ));
                }
                self.stream(&it, out, sha, size)
            }
            _ => {
                let tool = match it.kind {
                    SceneKind::Voice | SceneKind::Bgm => (self.tools.audio_to_opus, "opus"),
                    _ => (self.tools.image_to_webp, "webp"),
                };
                let (file, ext) = self.convert(&src, &it.sha256, Some(tool))?;
                let rel = format!("assets/{}.{ext}", it.id);
                let byte_size = std::fs::metadata(&file).map(|m| m.len()).unwrap_or(0);
                self.files.insert(rel.clone(), file);
                self.assets.insert(it.id.clone(), PackedAsset { kind: it.kind, path: rel, byte_size });
            }
        }
        Ok(())
    }

    fn stream(&mut self, it: &SceneItem, file: PathBuf, sha256: String, byte_size: u64) {
        self.streamed.push(VnStreamed { scene_id: it.id.clone(), sha256, byte_size, kind: it.kind, file_path: file.to_string_lossy().into() });
    }

    /// Tệp cũ ngoài kho (v1): ảnh → webp, âm → opus, còn lại giữ nguyên; trả đường dẫn trong zip.
    fn add_legacy(&mut self, path: &str, audio: bool) -> Result<Option<String>, String> {
        if let Some(rel) = self.legacy.get(path) {
            return Ok(Some(rel.clone()));
        }
        let src = Path::new(path);
        if !src.is_file() {
            self.warnings.push(format!("Tệp cũ không còn: {path}"));
            return Ok(None);
        }
        let (sha, _) = sha256_file(src)?;
        let ext = ext_of(src);
        let tool = if audio {
            Some((self.tools.audio_to_opus, "opus"))
        } else if is_image(&ext) {
            Some((self.tools.image_to_webp, "webp"))
        } else {
            None
        };
        let (file, out_ext) = self.convert(src, &sha, tool)?;
        let rel = format!("assets/legacy-{}.{out_ext}", &sha[..12]);
        self.files.insert(rel.clone(), file);
        self.legacy.insert(path.to_string(), rel.clone());
        Ok(Some(rel))
    }
}

pub fn pack_episode(conn: &Connection, projects_root: &Path, series: &str, slug: &str, tools: &PackTools) -> Result<VnPackV2Result, String> {
    let issues = lint_saved(conn, projects_root, series, slug)?;
    if has_errors(&issues) {
        let errs: Vec<_> = issues.iter().filter(|i| i.severity == VnSeverity::Error).collect();
        return Err(format!("Chặn đóng gói: kiểm tuyến còn {} lỗi. Lỗi đầu: {}", errs.len(), errs[0].message_vi));
    }
    let s = series_get(projects_root, series)?;
    let mut ep: VnEpisodeV2 = episode_get(projects_root, series, slug)?;
    let dist = series_dir(projects_root, &s.slug)?.parent().map(|p| p.join("dist")).ok_or("Sai thư mục bộ VN.")?;
    let mut pk = Packer {
        conn,
        tools,
        cache: dist.join("cache"),
        streamed_dir: dist.join("streamed"),
        files: BTreeMap::new(),
        assets: BTreeMap::new(),
        streamed: Vec::new(),
        legacy: HashMap::new(),
        warnings: issues.iter().map(|i| i.message_vi.clone()).collect(),
    };

    for n in &mut ep.nodes {
        if let Some(id) = n.scene.asset.scene_id.clone().filter(|s| !s.is_empty()) {
            pk.add_scene(&id)?;
        } else if let Some(p) = n.scene.asset.legacy_path.clone().filter(|s| !s.is_empty()) {
            n.scene.asset.legacy_path = pk.add_legacy(&p, false)?;
        }
        if let Some(v) = n.voice_scene_id.clone().filter(|s| !s.is_empty()) {
            if n.voice_text_hash.as_deref() == Some(text_hash(&n.text_vi).as_str()) {
                pk.add_scene(&v)?;
            } else {
                pk.warnings.push(format!("Câu {}: giọng lỗi thời, bỏ khỏi gói (chơi không giọng).", n.id));
                n.voice_scene_id = None;
                n.voice_text_hash = None;
            }
        }
        if let Some(p) = n.legacy_voice_path.clone().filter(|s| !s.is_empty()) {
            n.legacy_voice_path = pk.add_legacy(&p, true)?;
        }
    }
    if let Some(b) = ep.bgm_scene_id.clone().filter(|s| !s.is_empty()) {
        pk.add_scene(&b)?;
    }
    let on_stage: Vec<String> = ep.nodes.iter().flat_map(|n| n.scene.stage.iter().map(|a| a.cast_id.clone())).collect();
    for c in s.cast.iter().filter(|c| on_stage.contains(&c.id)) {
        if let Some(m) = c.model_scene_id.as_deref().filter(|s| !s.is_empty()) {
            pk.add_scene(m)?;
        }
    }

    let series_slim = serde_json::json!({
        "schema_version": s.schema_version, "slug": s.slug, "title_vi": s.title_vi, "title_en": s.title_en,
        "cast": s.cast,
        "canon": s.canon.iter().filter(|c| c.chapter == ep.chapter).collect::<Vec<_>>(),
    });
    let manifest = serde_json::json!({
        "schema_version": "2", "series": s.slug, "slug": ep.slug,
        "assets": pk.assets,
        "streamed": pk.streamed.iter().map(|x| serde_json::json!({
            "scene_id": x.scene_id, "sha256": x.sha256, "byte_size": x.byte_size, "kind": x.kind,
        })).collect::<Vec<_>>(),
        "streamed_bytes": pk.streamed.iter().map(|x| x.byte_size).sum::<u64>(),
    });

    std::fs::create_dir_all(&dist).map_err(|e| format!("Không tạo được {}: {e}", dist.display()))?;
    let zip_path = dist.join(format!("vn_episode_{}.zip", ep.slug));
    let tmp = dist.join(format!("vn_episode_{}.zip.tmp", ep.slug));
    let write = || -> Result<(), String> {
        let mut z = zip::ZipWriter::new(std::fs::File::create(&tmp).map_err(|e| e.to_string())?);
        let opts = SimpleFileOptions::default().compression_method(zip::CompressionMethod::Deflated);
        let stored = SimpleFileOptions::default().compression_method(zip::CompressionMethod::Stored);
        for (name, value) in [("episode.json", serde_json::to_value(&ep).map_err(|e| e.to_string())?), ("series.json", series_slim), ("manifest.json", manifest)] {
            z.start_file(name, opts).map_err(|e| e.to_string())?;
            z.write_all(serde_json::to_string_pretty(&value).map_err(|e| e.to_string())?.as_bytes()).map_err(|e| e.to_string())?;
        }
        for (rel, src) in &pk.files {
            // webp/opus đã nén sẵn, deflate thêm chỉ tốn thời gian.
            z.start_file(rel.as_str(), stored).map_err(|e| e.to_string())?;
            let mut f = std::fs::File::open(src).map_err(|e| format!("Không đọc được {}: {e}", src.display()))?;
            std::io::copy(&mut f, &mut z).map_err(|e| e.to_string())?;
        }
        z.finish().map_err(|e| e.to_string())?;
        std::fs::rename(&tmp, &zip_path).map_err(|e| e.to_string())
    };
    write().map_err(|e| {
        let _ = std::fs::remove_file(&tmp);
        format!("Không ghi được gói {}: {e}", zip_path.display())
    })?;
    let size_bytes = std::fs::metadata(&zip_path).map(|m| m.len()).unwrap_or(0);
    Ok(VnPackV2Result { zip_path: zip_path.to_string_lossy().into(), size_bytes, streamed: pk.streamed, warnings: pk.warnings })
}

// ---------------- Công cụ thật ----------------

fn run_hidden(exe: &str, args: &[&str]) -> Result<(), String> {
    let mut cmd = std::process::Command::new(exe);
    cmd.args(args);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(crate::ai_cli::CREATE_NO_WINDOW);
    }
    let out = cmd.output().map_err(|e| format!("Không chạy được {exe}: {e}"))?;
    if out.status.success() {
        return Ok(());
    }
    let err = String::from_utf8_lossy(&out.stderr);
    Err(format!("{exe} lỗi: {}", err.lines().rev().take(3).collect::<Vec<_>>().join(" | ")))
}

fn ffmpeg_webp(src: &Path, out: &Path) -> Result<(), String> {
    let (s, o) = (src.to_string_lossy(), out.to_string_lossy());
    run_hidden(&crate::gpu_queue::resolve_ffmpeg_bin(), &["-y", "-v", "error", "-i", &s, "-c:v", "libwebp", "-quality", "85", "-f", "webp", &o])
}

fn ffmpeg_opus(src: &Path, out: &Path) -> Result<(), String> {
    let (s, o) = (src.to_string_lossy(), out.to_string_lossy());
    run_hidden(&crate::gpu_queue::resolve_ffmpeg_bin(), &["-y", "-v", "error", "-i", &s, "-vn", "-c:a", "libopus", "-b:a", "96k", "-f", "ogg", &o])
}

fn gltf_transform_cli() -> PathBuf {
    let rel = Path::new("bin").join("tools").join("gltf-transform").join("node_modules").join("@gltf-transform").join("cli").join("bin").join("cli.js");
    let installed = crate::db::akunarch_install_root().join(&rel);
    if installed.is_file() {
        installed
    } else {
        Path::new(r"E:\Akunarch").join(rel)
    }
}

fn node_exe() -> String {
    let pf = Path::new(r"C:\Program Files\nodejs\node.exe");
    if pf.is_file() {
        pf.to_string_lossy().into()
    } else {
        "node".into()
    }
}

/// Thông số đo trên `pha_v2_1m.glb` (ledger GĐ2): meshopt + webp 2048, giữ chi tiết mặt (sai số 0,001).
fn gltf_meshopt(src: &Path, out: &Path) -> Result<(), String> {
    let cli = gltf_transform_cli();
    if !cli.is_file() {
        return Err(format!("Thiếu gltf-transform: {}", cli.display()));
    }
    let (c, s, o) = (cli.to_string_lossy(), src.to_string_lossy(), out.to_string_lossy());
    run_hidden(
        &node_exe(),
        &[&c, "optimize", &s, &o, "--compress", "meshopt", "--texture-compress", "webp", "--texture-size", "2048", "--simplify-ratio", "0.25", "--simplify-error", "0.001"],
    )
}

pub fn real_tools() -> PackTools<'static> {
    PackTools { image_to_webp: &ffmpeg_webp, audio_to_opus: &ffmpeg_opus, glb_meshopt: &gltf_meshopt }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::scene_library::{scene_import, Actor, SceneImportInput, SceneKind};
    use crate::vn_v2::*;
    use std::io::Read;

    fn mem() -> Connection {
        let c = Connection::open_in_memory().unwrap();
        crate::db::init_schema(&c).unwrap();
        c
    }

    fn tmp(tag: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("akunarch_vnpack_{tag}_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    fn copy_tool(src: &Path, out: &Path) -> Result<(), String> {
        std::fs::copy(src, out).map(|_| ()).map_err(|e| e.to_string())
    }

    fn test_tools() -> PackTools<'static> {
        PackTools { image_to_webp: &copy_tool, audio_to_opus: &copy_tool, glb_meshopt: &copy_tool }
    }

    struct Fixture {
        conn: Connection,
        root: PathBuf,
        lib: PathBuf,
        still: String,
        clip: String,
        voice1: String,
        voice2: String,
        model: String,
    }

    fn fixture(tag: &str) -> Fixture {
        let conn = mem();
        let d = tmp(tag);
        let (root, lib) = (d.join("projects"), d.join("library"));
        let imp = |name: &str, kind: SceneKind, bytes: &[u8]| {
            let src = d.join(name);
            std::fs::write(&src, bytes).unwrap();
            scene_import(&conn, &lib, &src, SceneImportInput { kind: Some(kind), ..Default::default() }, &Actor::App).unwrap().id
        };
        let still = imp("nen.png", SceneKind::Still, b"png-nen");
        let clip = imp("canh.mp4", SceneKind::Clip, b"mp4-canh-nang");
        let voice1 = imp("g1.wav", SceneKind::Voice, b"wav-1");
        let voice2 = imp("g2.wav", SceneKind::Voice, b"wav-2");
        let model = imp("pha.glb", SceneKind::Model3d, b"glb-pha");
        Fixture { conn, root, lib, still, clip, voice1, voice2, model }
    }

    fn episode(f: &Fixture) -> VnEpisodeV2 {
        let n1 = VnNodeV2 {
            id: "n1".into(),
            speaker_id: "pha".into(),
            text_vi: "Trời lạnh quá.".into(),
            next_node_id: Some("n2".into()),
            scene: VnScene { kind: VnSceneKind::Stage3d, asset: VnAssetRef { scene_id: Some(f.still.clone()), legacy_path: None }, stage: vec![VnStageActor { cast_id: "pha".into(), hologram: true, ..Default::default() }], ..Default::default() },
            voice_scene_id: Some(f.voice1.clone()),
            voice_text_hash: Some(text_hash("Trời lạnh quá.")),
            ..Default::default()
        };
        let n2 = VnNodeV2 {
            id: "n2".into(),
            speaker_id: "pha".into(),
            text_vi: "Chữ đã sửa sau khi lồng giọng.".into(),
            scene: VnScene { kind: VnSceneKind::Clip, asset: VnAssetRef { scene_id: Some(f.clip.clone()), legacy_path: None }, ..Default::default() },
            voice_scene_id: Some(f.voice2.clone()),
            voice_text_hash: Some(text_hash("Chữ cũ.")),
            ending: Some(VnEnding { kind: VnEndingKind::TrueEnd, title_vi: "Hết".into() }),
            ..Default::default()
        };
        VnEpisodeV2 { slug: "ch06".into(), chapter: 6, entry_node_id: "n1".into(), nodes: vec![n1, n2], ..Default::default() }
    }

    fn save(f: &Fixture, ep: VnEpisodeV2) {
        let mut s = default_series("akunalia", "Akunalia");
        s.cast.iter_mut().find(|c| c.id == "pha").unwrap().model_scene_id = Some(f.model.clone());
        s.canon.push(VnChapterCanon { chapter: 6, milestones: vec![] });
        s.canon.push(VnChapterCanon { chapter: 7, milestones: vec![VnMilestone { id: "m7".into(), order: 1, ..Default::default() }] });
        series_save(&f.conn, &f.root, s, &Actor::App).unwrap();
        episode_save(&f.conn, &f.root, "akunalia", ep, &Actor::App).unwrap();
    }

    fn zip_names(path: &str) -> Vec<String> {
        let mut z = zip::ZipArchive::new(std::fs::File::open(path).unwrap()).unwrap();
        (0..z.len()).map(|i| z.by_index(i).unwrap().name().to_string()).collect()
    }

    fn zip_json(path: &str, name: &str) -> serde_json::Value {
        let mut z = zip::ZipArchive::new(std::fs::File::open(path).unwrap()).unwrap();
        let mut s = String::new();
        z.by_name(name).unwrap().read_to_string(&mut s).unwrap();
        serde_json::from_str(&s).unwrap()
    }

    #[test]
    fn pack_refuses_on_lint_error() {
        let f = fixture("refuse");
        let mut ep = episode(&f);
        ep.nodes[0].next_node_id = Some("khong-co".into());
        save(&f, ep);
        let err = pack_episode(&f.conn, &f.root, "akunalia", "ch06", &test_tools()).unwrap_err();
        assert!(err.contains("kiểm tuyến"), "{err}");
        assert!(!f.root.join("akunalia/dist/vn_episode_ch06.zip").exists());
    }

    #[test]
    fn pack_excludes_clips_lists_streamed() {
        let f = fixture("streamed");
        save(&f, episode(&f));
        let out = pack_episode(&f.conn, &f.root, "akunalia", "ch06", &test_tools()).unwrap();
        assert!(out.zip_path.ends_with("vn_episode_ch06.zip"));
        assert_eq!(PathBuf::from(&out.zip_path), f.root.join("akunalia").join("dist").join("vn_episode_ch06.zip"));
        assert_eq!(out.size_bytes, std::fs::metadata(&out.zip_path).unwrap().len());

        let names = zip_names(&out.zip_path);
        for must in ["episode.json", "series.json", "manifest.json", &format!("assets/{}.webp", f.still)] {
            assert!(names.iter().any(|n| n == must), "thiếu {must} trong {names:?}");
        }
        assert!(!names.iter().any(|n| n.ends_with(".mp4") || n.ends_with(".glb")), "{names:?}");

        let kinds: Vec<(String, SceneKind)> = out.streamed.iter().map(|s| (s.scene_id.clone(), s.kind)).collect();
        assert!(kinds.contains(&(f.clip.clone(), SceneKind::Clip)));
        assert!(kinds.contains(&(f.model.clone(), SceneKind::Model3d)));
        assert_eq!(out.streamed.len(), 2);
        let model = out.streamed.iter().find(|s| s.kind == SceneKind::Model3d).unwrap();
        assert!(Path::new(&model.file_path).is_file(), "mô hình đã nén nằm sẵn để tải lên");
        assert!(model.file_path.contains("streamed"));

        let manifest = zip_json(&out.zip_path, "manifest.json");
        assert_eq!(manifest["streamed"].as_array().unwrap().len(), 2);
        assert!(manifest["streamed"][0].get("file_path").is_none(), "manifest không lộ đường dẫn máy anh");
        assert_eq!(manifest["assets"][&f.still]["path"], format!("assets/{}.webp", f.still));

        let series = zip_json(&out.zip_path, "series.json");
        assert_eq!(series["canon"].as_array().unwrap().len(), 1, "chỉ canon của chương 6");
        assert_eq!(series["cast"].as_array().unwrap().len(), 7);
        let raw = std::fs::read_to_string(f.lib.join("still").join(format!("{}.png", f.still))).unwrap();
        assert_eq!(raw, "png-nen");
    }

    #[test]
    fn pack_drops_stale_voice() {
        let f = fixture("stale");
        save(&f, episode(&f));
        let out = pack_episode(&f.conn, &f.root, "akunalia", "ch06", &test_tools()).unwrap();
        let names = zip_names(&out.zip_path);
        assert!(names.contains(&format!("assets/{}.opus", f.voice1)));
        assert!(!names.iter().any(|n| n.contains(&f.voice2)), "{names:?}");
        let ep = zip_json(&out.zip_path, "episode.json");
        assert_eq!(ep["schema_version"], "2");
        assert_eq!(ep["nodes"][0]["voice_scene_id"], f.voice1.as_str());
        assert!(ep["nodes"][1]["voice_scene_id"].is_null());
        assert!(out.warnings.iter().any(|w| w.contains("n2")), "{:?}", out.warnings);
    }
}
