//! Kiểm tuyến VN v2: mốc canon đủ + đúng thứ tự trên mọi đường tới kết thật, không trỏ hụt, mục kho còn đó.
use crate::scene_library::{ReviewStatus, SceneItem};
use crate::vn_v2::{text_hash, VnChapterCanon, VnEndingKind, VnEpisodeV2, VnNodeV2};
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use std::collections::{HashMap, HashSet, VecDeque};
use std::path::Path;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum VnSeverity {
    Error,
    Warning,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct VnLintIssue {
    pub code: String,
    pub severity: VnSeverity,
    pub node_id: Option<String>,
    pub message_vi: String,
}

pub fn has_errors(issues: &[VnLintIssue]) -> bool {
    issues.iter().any(|i| i.severity == VnSeverity::Error)
}

struct Out(Vec<VnLintIssue>, HashSet<(String, Option<String>, String)>);

impl Out {
    fn push(&mut self, code: &str, severity: VnSeverity, node: Option<&str>, msg: String) {
        // Mốc thiếu/sai thứ tự báo 1 lần mỗi câu dù nhiều đường cùng tới.
        let key_msg = if code.starts_with("milestone_") { String::new() } else { msg.clone() };
        if self.1.insert((code.to_string(), node.map(str::to_string), key_msg)) {
            self.0.push(VnLintIssue { code: code.into(), severity, node_id: node.map(str::to_string), message_vi: msg });
        }
    }
    fn err(&mut self, code: &str, node: Option<&str>, msg: String) {
        self.push(code, VnSeverity::Error, node, msg);
    }
    fn warn(&mut self, code: &str, node: Option<&str>, msg: String) {
        self.push(code, VnSeverity::Warning, node, msg);
    }
}

fn successors(n: &VnNodeV2) -> impl Iterator<Item = &str> {
    n.next_node_id.as_deref().into_iter().chain(n.choices.iter().map(|c| c.target_node_id.as_str())).filter(|s| !s.trim().is_empty())
}

pub fn lint_episode(
    ep: &VnEpisodeV2,
    canon: Option<&VnChapterCanon>,
    cast_ids: &HashSet<String>,
    lookup: &dyn Fn(&str) -> Option<SceneItem>,
) -> Vec<VnLintIssue> {
    let mut out = Out(Vec::new(), HashSet::new());
    let by_id: HashMap<&str, &VnNodeV2> = ep.nodes.iter().map(|n| (n.id.as_str(), n)).collect();
    let vars: HashSet<&str> = ep.vars.iter().map(|v| v.id.as_str()).collect();

    // Từng câu: trỏ hụt, người nói, biến, mục kho, giọng.
    let check_asset = |out: &mut Out, node: Option<&str>, what: &str, scene_id: &str| {
        let at = node.map(|n| format!("Câu {n}: ")).unwrap_or_default();
        match lookup(scene_id) {
            None => out.err("asset_missing", node, format!("{at}{what} '{scene_id}' không còn trong Kho cảnh.")),
            Some(it) if !Path::new(&it.file_path).is_file() => {
                out.err("asset_missing", node, format!("{at}tệp của {what} '{scene_id}' bị mất ({}).", it.file_path))
            }
            Some(it) if it.status == ReviewStatus::Nhap => {
                out.warn("asset_not_approved", node, format!("{at}{what} '{scene_id}' còn là nháp, chưa duyệt."))
            }
            Some(_) => {}
        }
    };
    for n in &ep.nodes {
        let id = n.id.as_str();
        for t in successors(n) {
            if !by_id.contains_key(t) {
                out.err("dangling_target", Some(id), format!("Câu {id} trỏ tới câu '{t}' không tồn tại."));
            }
        }
        if !n.speaker_id.trim().is_empty() && !cast_ids.contains(&n.speaker_id) {
            out.err("speaker_missing", Some(id), format!("Câu {id}: người nói '{}' không có trong dàn nhân vật.", n.speaker_id));
        }
        for a in &n.scene.stage {
            if !cast_ids.contains(&a.cast_id) {
                out.err("speaker_missing", Some(id), format!("Câu {id}: nhân vật trên sân khấu '{}' không có trong dàn nhân vật.", a.cast_id));
            }
        }
        for c in &n.choices {
            let used = c.effects.iter().map(|e| e.var.as_str()).chain(c.require.as_ref().map(|r| r.var.as_str()));
            for v in used {
                if !vars.contains(v) {
                    out.err("var_undefined", Some(id), format!("Câu {id}, lựa chọn {}: biến '{v}' chưa khai báo.", c.id));
                }
            }
        }
        if let Some(sc) = n.scene.asset.scene_id.as_deref().filter(|s| !s.is_empty()) {
            check_asset(&mut out, Some(id), "cảnh", sc);
        } else if let Some(p) = n.scene.asset.legacy_path.as_deref().filter(|s| !s.is_empty()) {
            if !Path::new(p).is_file() {
                out.err("asset_missing", Some(id), format!("Câu {id}: tệp cảnh cũ bị mất ({p})."));
            }
        }
        match n.voice_scene_id.as_deref().filter(|s| !s.is_empty()) {
            Some(v) => {
                check_asset(&mut out, Some(id), "giọng", v);
                if n.voice_text_hash.as_deref() != Some(text_hash(&n.text_vi).as_str()) {
                    out.warn("voice_stale", Some(id), format!("Câu {id}: chữ đã sửa sau khi lồng giọng, giọng cũ lỗi thời."));
                }
            }
            None if !n.text_vi.trim().is_empty() && n.legacy_voice_path.is_none() => {
                out.warn("voice_missing", Some(id), format!("Câu {id} chưa có giọng."))
            }
            None => {}
        }
    }
    if let Some(b) = ep.bgm_scene_id.as_deref().filter(|s| !s.is_empty()) {
        check_asset(&mut out, None, "nhạc nền", b);
    }

    // Đồ thị: từ câu đầu.
    let Some(entry) = by_id.get(ep.entry_node_id.as_str()) else {
        out.err("entry_missing", None, format!("Câu mở đầu '{}' không tồn tại.", ep.entry_node_id));
        prose(ep, &mut out);
        return out.0;
    };
    let mut reach: HashSet<&str> = HashSet::new();
    let mut q = VecDeque::from([entry.id.as_str()]);
    while let Some(id) = q.pop_front() {
        if !reach.insert(id) {
            continue;
        }
        if let Some(n) = by_id.get(id) {
            q.extend(successors(n).filter(|t| by_id.contains_key(t)));
        }
    }
    for n in &ep.nodes {
        if !reach.contains(n.id.as_str()) {
            out.warn("orphan_node", Some(&n.id), format!("Câu {} không đi tới được từ câu mở đầu.", n.id));
        }
    }
    let is_true_end = |n: &VnNodeV2| n.ending.as_ref().is_some_and(|e| e.kind == VnEndingKind::TrueEnd);
    if !reach.iter().any(|id| is_true_end(by_id[id])) {
        out.err("no_true_ending", None, "Không đường nào tới được kết thật.".into());
    }

    // Mốc canon: duyệt trạng thái (câu, số mốc đã qua đúng thứ tự); `visited` chặn vòng lặp.
    let mut milestones: Vec<_> = canon.map(|c| c.milestones.iter().collect()).unwrap_or_default();
    milestones.sort_by_key(|m| m.order);
    let pos: HashMap<&str, usize> = milestones.iter().enumerate().map(|(i, m)| (m.id.as_str(), i)).collect();
    for n in &ep.nodes {
        if let Some(m) = n.milestone_id.as_deref().filter(|m| !m.is_empty() && !pos.contains_key(m)) {
            out.warn("milestone_unknown", Some(&n.id), format!("Câu {}: mốc '{m}' không có trong canon chương {}.", n.id, ep.chapter));
        }
    }
    let mut visited: HashSet<(&str, usize)> = HashSet::new();
    let mut q = VecDeque::from([(entry.id.as_str(), 0usize)]);
    while let Some((id, before)) = q.pop_front() {
        if !visited.insert((id, before)) {
            continue;
        }
        let n = by_id[id];
        let mut i = before;
        if let Some(&p) = n.milestone_id.as_deref().and_then(|m| pos.get(m)) {
            if p == i {
                i += 1;
            } else if p > i {
                out.err(
                    "milestone_order",
                    Some(id),
                    format!("Câu {id}: mốc '{}' tới trước mốc '{}' (sai thứ tự canon).", milestones[p].id, milestones[i].id),
                );
                continue;
            }
        }
        if let Some(end) = &n.ending {
            if end.kind == VnEndingKind::TrueEnd && i < milestones.len() {
                out.err(
                    "milestone_missing",
                    Some(id),
                    format!(
                        "Kết thật {id} tới được mà chưa qua mốc '{}' ({}). Kiểm tuyến xét mọi lựa chọn như đi được, kể cả lựa chọn có điều kiện.",
                        milestones[i].id, milestones[i].summary_vi
                    ),
                );
            }
            continue;
        }
        q.extend(successors(n).filter(|t| by_id.contains_key(t)).map(|t| (t, i)));
    }

    prose(ep, &mut out);
    out.0
}

/// Dùng lại bộ soát chữ v1 (Rule #36 / #34): lỗi chặn → `error`, gợi ý → `warning`.
fn prose(ep: &VnEpisodeV2, out: &mut Out) {
    let nodes: Vec<_> = ep
        .nodes
        .iter()
        .map(|n| serde_json::json!({ "id": n.id, "text_vi": n.text_vi, "text_en": n.text_en, "choices": n.choices, "hotspots": n.hotspots }))
        .collect();
    let doc = serde_json::json!({
        "synopsis_vi": ep.synopsis_vi, "synopsis_en": ep.synopsis_en,
        "nodes": nodes, "tips": ep.tips, "memory_shards": ep.memory_shards,
    });
    let Ok(doc) = serde_json::from_value::<crate::workbenches::VnEpisodeDocument>(doc) else { return };
    for i in crate::workbenches::lint_vn_episode_prose(&doc) {
        // `node:<id>`, `choice:<id>:<lựa chọn>`, `hotspot:<id>:<điểm>` gắn được vào câu; synopsis/tip/shard thì không.
        let mut parts = i.location.split(':');
        let node = match parts.next() {
            Some("node" | "choice" | "hotspot") => parts.next(),
            _ => None,
        };
        if i.severity == "blocker" {
            out.err("prose", node, i.message);
        } else {
            out.warn("prose", node, i.message);
        }
    }
}

/// Kiểm tập đã lưu: lấy canon theo chương + dàn nhân vật từ bộ, tra mục kho trong `scene_library`.
pub fn lint_saved(conn: &Connection, projects_root: &Path, series: &str, slug: &str) -> Result<Vec<VnLintIssue>, String> {
    let s = crate::vn_v2::series_get(projects_root, series)?;
    let ep = crate::vn_v2::episode_get(projects_root, series, slug)?;
    let canon = s.canon.iter().find(|c| c.chapter == ep.chapter);
    let cast: HashSet<String> = s.cast.iter().map(|c| c.id.clone()).collect();
    let lookup = |id: &str| crate::scene_library::scene_get(conn, id).ok().flatten();
    Ok(lint_episode(&ep, canon, &cast, &lookup))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::scene_library::{ReviewStatus, SceneItem, SceneKind};
    use crate::vn_v2::*;

    fn n(id: &str, next: Option<&str>) -> VnNodeV2 {
        VnNodeV2 { id: id.into(), speaker_id: "pha".into(), text_vi: format!("Câu {id}."), next_node_id: next.map(Into::into), ..Default::default() }
    }
    fn ms(id: &str, node: VnNodeV2) -> VnNodeV2 {
        VnNodeV2 { milestone_id: Some(id.into()), ..node }
    }
    fn end(id: &str, kind: VnEndingKind) -> VnNodeV2 {
        VnNodeV2 { ending: Some(VnEnding { kind, title_vi: "Kết".into() }), ..n(id, None) }
    }
    fn choice(id: &str, target: &str) -> VnChoiceV2 {
        VnChoiceV2 { id: id.into(), label_vi: id.into(), target_node_id: target.into(), ..Default::default() }
    }
    fn ep(nodes: Vec<VnNodeV2>) -> VnEpisodeV2 {
        VnEpisodeV2 { slug: "t".into(), chapter: 6, entry_node_id: nodes[0].id.clone(), nodes, ..Default::default() }
    }
    fn canon(ids: &[&str]) -> VnChapterCanon {
        VnChapterCanon {
            chapter: 6,
            milestones: ids
                .iter()
                .enumerate()
                .map(|(i, id)| VnMilestone { id: (*id).into(), order: i as u32 + 1, summary_vi: format!("Mốc {id}"), timeline: 1 })
                .collect(),
        }
    }
    fn cast() -> HashSet<String> {
        ["pha", "tom"].iter().map(|s| s.to_string()).collect()
    }
    fn no_lib(_: &str) -> Option<SceneItem> {
        None
    }
    fn run(e: &VnEpisodeV2, c: Option<&VnChapterCanon>) -> Vec<VnLintIssue> {
        lint_episode(e, c, &cast(), &no_lib)
    }
    fn codes(issues: &[VnLintIssue]) -> Vec<&str> {
        issues.iter().map(|i| i.code.as_str()).collect()
    }
    fn count(issues: &[VnLintIssue], code: &str) -> usize {
        issues.iter().filter(|i| i.code == code).count()
    }

    #[test]
    fn clean_episode_has_no_errors() {
        let e = ep(vec![n("a", Some("b")), ms("m1", n("b", Some("c"))), ms("m2", n("c", Some("z"))), end("z", VnEndingKind::TrueEnd)]);
        let issues = run(&e, Some(&canon(&["m1", "m2"])));
        assert!(issues.iter().all(|i| i.severity != VnSeverity::Error), "{issues:?}");
    }

    #[test]
    fn entry_missing() {
        let mut e = ep(vec![end("z", VnEndingKind::TrueEnd)]);
        e.entry_node_id = "khong".into();
        assert!(codes(&run(&e, None)).contains(&"entry_missing"));
    }

    #[test]
    fn dangling_target() {
        let mut a = n("a", Some("z"));
        a.choices.push(choice("c", "mat"));
        let issues = run(&ep(vec![a, end("z", VnEndingKind::TrueEnd)]), None);
        assert_eq!(count(&issues, "dangling_target"), 1);
        assert_eq!(issues.iter().find(|i| i.code == "dangling_target").unwrap().node_id.as_deref(), Some("a"));
    }

    #[test]
    fn no_true_ending() {
        let issues = run(&ep(vec![n("a", Some("b")), end("b", VnEndingKind::BadEnd)]), None);
        assert_eq!(count(&issues, "no_true_ending"), 1);
    }

    #[test]
    fn milestone_missing() {
        let mut a = n("a", Some("b"));
        a.choices = vec![choice("tat", "z"), choice("dai", "b")];
        let e = ep(vec![a, ms("m1", n("b", Some("z"))), end("z", VnEndingKind::TrueEnd)]);
        let issues = run(&e, Some(&canon(&["m1"])));
        assert_eq!(count(&issues, "milestone_missing"), 1, "{issues:?}");
        assert!(issues.iter().any(|i| i.message_vi.contains("m1")));
    }

    #[test]
    fn milestone_order() {
        let e = ep(vec![ms("m2", n("a", Some("b"))), ms("m1", n("b", Some("z"))), end("z", VnEndingKind::TrueEnd)]);
        let issues = run(&e, Some(&canon(&["m1", "m2"])));
        assert_eq!(count(&issues, "milestone_order"), 1, "{issues:?}");
    }

    #[test]
    fn milestone_repeat_is_allowed() {
        let e = ep(vec![ms("m1", n("a", Some("b"))), ms("m1", n("b", Some("c"))), ms("m2", n("c", Some("z"))), end("z", VnEndingKind::TrueEnd)]);
        let issues = run(&e, Some(&canon(&["m1", "m2"])));
        assert_eq!(count(&issues, "milestone_order") + count(&issues, "milestone_missing"), 0, "{issues:?}");
    }

    #[test]
    fn asset_missing_and_not_approved() {
        let dir = std::env::temp_dir().join(format!("akunarch_vnlint_{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let real = dir.join("nen.png");
        std::fs::write(&real, b"x").unwrap();
        let item = |id: &str, path: &Path, status| SceneItem {
            id: id.into(),
            kind: SceneKind::Still,
            file_path: path.to_string_lossy().into(),
            title: String::new(),
            chapter: None,
            characters: vec![],
            tags: vec![],
            duration_sec: None,
            source_app: "akunarch".into(),
            status,
            byte_size: 1,
            sha256: String::new(),
            created_at: String::new(),
            updated_at: String::new(),
        };
        let lib = |id: &str| match id {
            "sc_ok" => Some(item("sc_ok", &real, ReviewStatus::Nhap)),
            "sc_mat_tep" => Some(item("sc_mat_tep", &dir.join("khong.png"), ReviewStatus::Duyet)),
            _ => None,
        };
        let with_asset = |id: &str, sc: &str, next: Option<&str>| {
            let mut x = n(id, next);
            x.scene.asset.scene_id = Some(sc.into());
            x
        };
        let e = ep(vec![
            with_asset("a", "sc_ok", Some("b")),
            with_asset("b", "sc_xoa", Some("c")),
            with_asset("c", "sc_mat_tep", Some("z")),
            end("z", VnEndingKind::TrueEnd),
        ]);
        let issues = lint_episode(&e, None, &cast(), &lib);
        assert_eq!(count(&issues, "asset_missing"), 2, "{issues:?}");
        assert_eq!(count(&issues, "asset_not_approved"), 1);
        assert!(issues.iter().any(|i| i.code == "asset_missing" && i.node_id.as_deref() == Some("c")));
    }

    #[test]
    fn speaker_missing() {
        let mut a = n("a", Some("z"));
        a.speaker_id = "nguoi-la".into();
        let issues = run(&ep(vec![a, end("z", VnEndingKind::TrueEnd)]), None);
        assert_eq!(count(&issues, "speaker_missing"), 1);
    }

    #[test]
    fn var_undefined() {
        let mut a = n("a", Some("z"));
        let mut c = choice("c", "z");
        c.effects.push(VnEffect { var: "chua-khai".into(), delta: 1 });
        a.choices.push(c);
        let issues = run(&ep(vec![a, end("z", VnEndingKind::TrueEnd)]), None);
        assert_eq!(count(&issues, "var_undefined"), 1);
    }

    #[test]
    fn orphan_node() {
        let issues = run(&ep(vec![n("a", Some("z")), end("z", VnEndingKind::TrueEnd), n("le", None)]), None);
        assert_eq!(count(&issues, "orphan_node"), 1);
        assert_eq!(issues.iter().find(|i| i.code == "orphan_node").unwrap().severity, VnSeverity::Warning);
    }

    #[test]
    fn voice_missing() {
        let issues = run(&ep(vec![n("a", Some("z")), end("z", VnEndingKind::TrueEnd)]), None);
        assert_eq!(count(&issues, "voice_missing"), 2);
    }

    #[test]
    fn edit_text_marks_voice_stale() {
        let mut a = n("a", Some("z"));
        a.voice_scene_id = Some("sc_giong".into());
        a.voice_text_hash = Some(text_hash(&a.text_vi));
        let mut e = ep(vec![a, end("z", VnEndingKind::TrueEnd)]);
        assert_eq!(count(&run(&e, None), "voice_stale"), 0);
        e.nodes[0].text_vi = "Câu đã sửa chữ.".into();
        let issues = run(&e, None);
        assert_eq!(count(&issues, "voice_stale"), 1);
        assert_eq!(issues.iter().find(|i| i.code == "voice_stale").unwrap().severity, VnSeverity::Warning);
    }

    #[test]
    fn cycle_terminates() {
        // b có lựa chọn vòng về a; không đường nào qua m2 → đúng 1 lỗi thiếu mốc.
        let mut b = ms("m1", n("b", None));
        b.choices = vec![choice("lai", "a"), choice("di", "z")];
        let e = ep(vec![n("a", Some("b")), b, end("z", VnEndingKind::TrueEnd)]);
        let issues = run(&e, Some(&canon(&["m1", "m2"])));
        assert_eq!(count(&issues, "milestone_missing"), 1, "{issues:?}");
        assert!(issues.iter().any(|i| i.code == "milestone_missing" && i.message_vi.contains("m2")));
    }

    #[test]
    fn bad_end_skipping_milestone_ok() {
        let mut a = n("a", Some("b"));
        a.choices = vec![choice("xau", "x"), choice("tot", "b")];
        let e = ep(vec![a, ms("m1", n("b", Some("z"))), end("x", VnEndingKind::BadEnd), end("z", VnEndingKind::TrueEnd)]);
        let issues = run(&e, Some(&canon(&["m1"])));
        assert_eq!(count(&issues, "milestone_missing") + count(&issues, "milestone_order"), 0, "{issues:?}");
    }

    #[test]
    fn prose_rule36_is_error() {
        let mut a = n("a", Some("z"));
        a.text_vi = "Dạ, em đi ạ.".into();
        let issues = run(&ep(vec![a, end("z", VnEndingKind::TrueEnd)]), None);
        assert!(issues.iter().any(|i| i.code == "prose" && i.severity == VnSeverity::Error), "{issues:?}");
    }
}
