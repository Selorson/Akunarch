//! Dọn cây tiến trình con mồ côi sau khi app chết ngang (crash, `panic = "abort"`, `taskkill /F`).
//!
//! Hai lớp, chỉ áp cho tiến trình do `run_hidden_command` bật (Blender, Python/TRELLIS/Hunyuan,
//! PowerShell → ktx, ComfyUI runner → máy chủ 8188 do runner tự bật, các `*-cli.exe`):
//!
//! 1. **Job Object `KILL_ON_JOB_CLOSE`** (chặn từ gốc): con được gán vào một job mà chỉ app giữ handle
//!    (handle không kế thừa). App chết kiểu gì thì nhân Windows cũng đóng handle → giết cả cây trong job,
//!    kể cả cháu bật sau khi gán. Bản thân app, WebView2, explorer, trình duyệt KHÔNG nằm trong job.
//! 2. **Sổ ghi tiến trình con** (lưới an toàn khi gán job lỗi, hoặc mồ côi từ bản app cũ): mỗi phiên ghi
//!    `<data_dir>\child_procs\<pid>-<giờ tạo>.json` gồm danh tính phiên chủ + từng con (PID + giờ tạo + exe).
//!    Khi khởi động: file của phiên ĐÃ CHẾT → con nào còn sống và khớp đủ 3 thứ thì giết cây của nó
//!    (hậu duệ phải được tạo sau cha, chống PID tái sử dụng), rồi xoá file. Phiên chủ còn sống thì bỏ qua.
//!    Không bao giờ so theo tên tiến trình: ComfyUI riêng của tác giả (8189), Blender anh tự mở, Co-Writer,
//!    ToneForge, Selorson không bao giờ có trong sổ nên không bao giờ bị đụng.

use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ProcIdentity {
    pub pid: u32,
    /// Giờ tạo tiến trình (FILETIME, đơn vị 100 ns) — khoá chống PID tái sử dụng.
    pub created: u64,
    /// Đường dẫn đầy đủ của exe (`QueryFullProcessImageNameW`).
    pub exe: String,
}

#[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct ChildLedger {
    pub owner: Option<ProcIdentity>,
    pub children: Vec<ProcIdentity>,
}

/// Tiến trình đang sống `live` có đúng là tiến trình đã ghi không: cùng PID, cùng giờ tạo, cùng exe.
pub fn same_process(recorded: &ProcIdentity, live: Option<&ProcIdentity>) -> bool {
    let Some(live) = live else {
        return false;
    };
    recorded.pid == live.pid
        && recorded.created != 0
        && recorded.created == live.created
        && !recorded.exe.trim().is_empty()
        && recorded.exe.trim().eq_ignore_ascii_case(live.exe.trim())
}

/// Danh sách `(pid, giờ tạo)` cần giết, gốc trước lá. `live(pid)` = danh tính tiến trình đang sống;
/// `snapshot` = `(pid, ppid, giờ tạo)` của mọi tiến trình (giờ tạo `None` khi không mở được).
/// Hậu duệ chỉ tính khi được tạo SAU cha: tiến trình có `ppid` trùng nhưng tạo trước là con của chủ cũ của PID đó.
pub fn plan_reap(
    ledger: &ChildLedger,
    live: &dyn Fn(u32) -> Option<ProcIdentity>,
    snapshot: &[(u32, u32, Option<u64>)],
) -> Vec<(u32, u64)> {
    if let Some(owner) = &ledger.owner {
        if same_process(owner, live(owner.pid).as_ref()) {
            return Vec::new(); // phiên chủ còn sống (app khác đang chạy) → không đụng
        }
    }
    let mut out = Vec::new();
    let mut seen = HashSet::new();
    for child in &ledger.children {
        let mut stack = Vec::new();
        match live(child.pid) {
            Some(ref live_proc) if same_process(child, Some(live_proc)) => {
                stack.push((child.pid, child.created));
            }
            Some(_) => {
                // PID đã bị tiến trình khác tái sử dụng → không đụng tới PID này hay con của nó
                continue;
            }
            None => {
                // Tiến trình vỏ bọc trực tiếp (powershell.exe / python runner) đã thoát trước khi app chết,
                // và PID chưa bị ai tái sử dụng → tìm các con trực tiếp sinh ra sau child.created để dọn mồ côi
                if child.created == 0 || child.exe.trim().is_empty() {
                    continue;
                }
                for (p, pp, c) in snapshot {
                    if let Some(c) = c {
                        if *pp == child.pid && *p != child.pid && *c >= child.created {
                            stack.push((*p, *c));
                        }
                    }
                }
            }
        }
        while let Some((pid, created)) = stack.pop() {
            if !seen.insert(pid) {
                continue;
            }
            out.push((pid, created));
            for (p, pp, c) in snapshot {
                if let Some(c) = c {
                    if *pp == pid && *p != pid && *c >= created {
                        stack.push((*p, *c));
                    }
                }
            }
        }
    }
    out
}

/// Sổ ghi của phiên hiện tại. Không có con thì xoá file (phiên bình thường không để lại gì).
struct ChildRegistry {
    path: PathBuf,
    ledger: ChildLedger,
}

impl ChildRegistry {
    fn add(&mut self, id: ProcIdentity) {
        self.ledger.children.push(id);
        self.save();
    }

    fn remove(&mut self, pid: u32, created: u64) {
        self.ledger
            .children
            .retain(|c| !(c.pid == pid && c.created == created));
        self.save();
    }

    fn save(&self) {
        if self.ledger.children.is_empty() {
            let _ = std::fs::remove_file(&self.path);
            return;
        }
        let Ok(json) = serde_json::to_vec_pretty(&self.ledger) else {
            return;
        };
        let tmp = self.path.with_extension("json.tmp");
        if std::fs::write(&tmp, json).is_ok() {
            let _ = std::fs::rename(&tmp, &self.path);
        }
    }
}

static REGISTRY: Mutex<Option<ChildRegistry>> = Mutex::new(None);

/// Giữ suốt đời tiến trình con; drop thì gạch con khỏi sổ.
pub struct ChildGuard {
    id: Option<(u32, u64)>,
}

impl Drop for ChildGuard {
    fn drop(&mut self) {
        let Some((pid, created)) = self.id else {
            return;
        };
        if let Ok(mut guard) = REGISTRY.lock() {
            if let Some(reg) = guard.as_mut() {
                reg.remove(pid, created);
            }
        }
    }
}

/// Job Object riêng cho từng lệnh `run_hidden_command` (`KILL_ON_JOB_CLOSE`).
/// Khi lệnh kết thúc, quá hạn hoặc bị hủy qua `gpu_cancel_job`, `Drop` đóng handle Job Object →
/// nhân Windows tự kết liễu tức thì toàn bộ cây tiến trình con + cháu (Blender, ComfyUI :8188, toktx, node...).
pub struct ScopedJobObject {
    #[cfg(windows)]
    handle: Option<isize>,
}

impl ScopedJobObject {
    pub fn new_and_assign(child: &tokio::process::Child) -> Self {
        #[cfg(windows)]
        {
            if let Some(raw_h) = child.raw_handle() {
                if let Some(job) = sys::create_kill_on_close_job() {
                    let ok = unsafe {
                        windows_sys::Win32::System::JobObjects::AssignProcessToJobObject(
                            job,
                            raw_h as windows_sys::Win32::Foundation::HANDLE,
                        )
                    };
                    if ok != 0 {
                        return Self {
                            handle: Some(job as isize),
                        };
                    }
                    unsafe {
                        windows_sys::Win32::Foundation::CloseHandle(job);
                    }
                }
            }
            Self { handle: None }
        }
        #[cfg(not(windows))]
        {
            let _ = child;
            Self {}
        }
    }
}

impl Drop for ScopedJobObject {
    fn drop(&mut self) {
        #[cfg(windows)]
        if let Some(h) = self.handle.take() {
            unsafe {
                windows_sys::Win32::Foundation::CloseHandle(
                    h as windows_sys::Win32::Foundation::HANDLE,
                );
            }
        }
    }
}

/// Đọc danh tính thực của một PID đang sống (dùng cho kiểm tra lockfile ComfyUI riêng cổng 8189).
pub fn process_identity(pid: u32) -> Option<ProcIdentity> {
    sys::identity(pid)
}

/// Gán con vào job của app và ghi sổ (sổ chỉ ghi khi `init` đã chạy — test không đụng file thật).
pub fn track(child: &tokio::process::Child) -> ChildGuard {
    #[cfg(windows)]
    {
        if let (Some(handle), Some(pid)) = (child.raw_handle(), child.id()) {
            let handle = handle as windows_sys::Win32::Foundation::HANDLE;
            if !sys::assign_to_app_job(handle) {
                eprintln!("[child_procs] không gán được PID {pid} vào Job Object, chỉ còn sổ ghi dự phòng");
            }
            if let Ok(mut guard) = REGISTRY.lock() {
                if let Some(reg) = guard.as_mut() {
                    if let Some(id) = sys::identity_of_handle(handle, pid) {
                        let key = (id.pid, id.created);
                        reg.add(id);
                        return ChildGuard { id: Some(key) };
                    }
                }
            }
        }
    }
    #[cfg(not(windows))]
    let _ = child;
    ChildGuard { id: None }
}

/// Dọn sổ của các phiên đã chết trong `dir`; trả về số tiến trình đã giết.
pub fn reap_dir(dir: &Path) -> usize {
    let Ok(entries) = std::fs::read_dir(dir) else {
        return 0;
    };
    let mut killed = 0;
    for entry in entries.flatten() {
        let path = entry.path();
        if path.extension().and_then(|e| e.to_str()) != Some("json") {
            continue;
        }
        let ledger = std::fs::read(&path)
            .ok()
            .and_then(|b| serde_json::from_slice::<ChildLedger>(&b).ok());
        let Some(ledger) = ledger else {
            let _ = std::fs::remove_file(&path); // file hỏng (ghi dở lúc chết) → không biết gì để giết
            continue;
        };
        if let Some(owner) = &ledger.owner {
            if same_process(owner, sys::identity(owner.pid).as_ref()) {
                continue; // sổ của một phiên app còn sống
            }
        }
        let snapshot = if ledger.children.is_empty() {
            Vec::new()
        } else {
            sys::snapshot()
        };
        for (pid, created) in plan_reap(&ledger, &sys::identity, &snapshot) {
            if sys::terminate_if_same(pid, created) {
                killed += 1;
            }
        }
        let _ = std::fs::remove_file(&path);
    }
    killed
}

/// Gọi 1 lần lúc khởi động app: dọn mồ côi của phiên trước rồi mở sổ cho phiên này.
pub fn init(dir: &Path) -> usize {
    let _ = std::fs::create_dir_all(dir);
    let killed = reap_dir(dir);
    if let Some(me) = sys::identity(std::process::id()) {
        let path = dir.join(format!("{}-{}.json", me.pid, me.created));
        if let Ok(mut guard) = REGISTRY.lock() {
            *guard = Some(ChildRegistry {
                path,
                ledger: ChildLedger {
                    owner: Some(me),
                    children: Vec::new(),
                },
            });
        }
    }
    killed
}

#[cfg(not(windows))]
mod sys {
    use super::ProcIdentity;
    pub fn identity(_pid: u32) -> Option<ProcIdentity> {
        None
    }
    pub fn snapshot() -> Vec<(u32, u32, Option<u64>)> {
        Vec::new()
    }
    pub fn terminate_if_same(_pid: u32, _created: u64) -> bool {
        false
    }
}

#[cfg(windows)]
mod sys {
    use super::ProcIdentity;
    use std::sync::OnceLock;
    use windows_sys::Win32::Foundation::{CloseHandle, FILETIME, HANDLE, STILL_ACTIVE};
    use windows_sys::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW, JobObjectExtendedLimitInformation,
        SetInformationJobObject, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    };
    use windows_sys::Win32::System::Threading::{
        GetExitCodeProcess, GetProcessTimes, OpenProcess, QueryFullProcessImageNameW,
        TerminateProcess, PROCESS_NAME_WIN32, PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_TERMINATE,
    };

    /// Job `KILL_ON_JOB_CLOSE`. `SECURITY_ATTRIBUTES` null → handle không kế thừa, con không giữ được job sống.
    pub fn create_kill_on_close_job() -> Option<HANDLE> {
        unsafe {
            let job = CreateJobObjectW(std::ptr::null(), std::ptr::null());
            if job.is_null() {
                return None;
            }
            let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
            info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
            let ok = SetInformationJobObject(
                job,
                JobObjectExtendedLimitInformation,
                &info as *const _ as *const core::ffi::c_void,
                std::mem::size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
            );
            if ok == 0 {
                CloseHandle(job);
                return None;
            }
            Some(job)
        }
    }

    pub(super) struct Job(pub(super) HANDLE);
    // Handle job chỉ đọc sau khi tạo, giữ tới lúc tiến trình app chết (không bao giờ đóng tay).
    unsafe impl Send for Job {}
    unsafe impl Sync for Job {}

    pub(super) static APP_JOB: OnceLock<Option<Job>> = OnceLock::new();

    pub fn assign_to_app_job(process: HANDLE) -> bool {
        match APP_JOB.get_or_init(|| create_kill_on_close_job().map(Job)) {
            Some(job) => unsafe { AssignProcessToJobObject(job.0, process) != 0 },
            None => false,
        }
    }

    /// Danh tính lấy thẳng từ handle (còn sống, giờ tạo, exe). Tiến trình đã thoát → `None`.
    pub fn identity_of_handle(h: HANDLE, pid: u32) -> Option<ProcIdentity> {
        unsafe {
            let mut code = 0u32;
            if GetExitCodeProcess(h, &mut code) == 0 || code != STILL_ACTIVE as u32 {
                return None;
            }
            let zero = FILETIME {
                dwLowDateTime: 0,
                dwHighDateTime: 0,
            };
            let (mut c, mut e, mut k, mut u) = (zero, zero, zero, zero);
            if GetProcessTimes(h, &mut c, &mut e, &mut k, &mut u) == 0 {
                return None;
            }
            let created = ((c.dwHighDateTime as u64) << 32) | c.dwLowDateTime as u64;
            let mut buf = [0u16; 1024];
            let mut len = buf.len() as u32;
            if QueryFullProcessImageNameW(h, PROCESS_NAME_WIN32, buf.as_mut_ptr(), &mut len) == 0 {
                return None;
            }
            Some(ProcIdentity {
                pid,
                created,
                exe: String::from_utf16_lossy(&buf[..len as usize]),
            })
        }
    }

    pub fn identity(pid: u32) -> Option<ProcIdentity> {
        unsafe {
            let h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
            if h.is_null() {
                return None;
            }
            let id = identity_of_handle(h, pid);
            CloseHandle(h);
            id
        }
    }

    pub fn snapshot() -> Vec<(u32, u32, Option<u64>)> {
        crate::vram_win32::sys::snapshot_processes()
            .into_iter()
            .map(|(pid, ppid, _)| (pid, ppid, identity(pid).map(|i| i.created)))
            .collect()
    }

    /// Mở handle, kiểm lại giờ tạo TRÊN CHÍNH handle đó rồi mới giết — PID có bị tái sử dụng giữa chừng cũng không giết nhầm.
    pub fn terminate_if_same(pid: u32, created: u64) -> bool {
        unsafe {
            let h = OpenProcess(
                PROCESS_TERMINATE | PROCESS_QUERY_LIMITED_INFORMATION,
                0,
                pid,
            );
            if h.is_null() {
                return false;
            }
            let ok = identity_of_handle(h, pid).is_some_and(|i| i.created == created)
                && TerminateProcess(h, 1) != 0;
            CloseHandle(h);
            ok
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn id(pid: u32, created: u64, exe: &str) -> ProcIdentity {
        ProcIdentity {
            pid,
            created,
            exe: exe.to_string(),
        }
    }

    const BLENDER: &str = r"E:\Tools\Blender 5.2\blender.exe";
    const PY: &str = r"E:\Akunarch\repos\ComfyUI\.venv\Scripts\python.exe";

    #[test]
    fn same_process_needs_pid_start_time_and_exe() {
        let rec = id(100, 5000, BLENDER);
        assert!(same_process(
            &rec,
            Some(&id(100, 5000, &BLENDER.to_uppercase()))
        ));
        assert!(
            !same_process(&rec, Some(&id(100, 5001, BLENDER))),
            "PID tái sử dụng: giờ tạo khác"
        );
        assert!(
            !same_process(&rec, Some(&id(100, 5000, r"C:\Other\blender.exe"))),
            "exe khác đường dẫn"
        );
        assert!(!same_process(&rec, Some(&id(101, 5000, BLENDER))));
        assert!(!same_process(&rec, None), "đã chết");
        assert!(
            !same_process(&id(100, 0, BLENDER), Some(&id(100, 0, BLENDER))),
            "giờ tạo 0 = không tin"
        );
        assert!(
            !same_process(&id(100, 5000, " "), Some(&id(100, 5000, " "))),
            "exe rỗng = không tin"
        );
    }

    #[test]
    fn stale_pid_with_different_start_time_is_never_killed() {
        // PID 100 đã ghi là blender của app; nay PID đó là Blender tác giả tự mở (trùng cả exe, khác giờ tạo)
        let ledger = ChildLedger {
            owner: Some(id(9, 1, "akunarch.exe")),
            children: vec![id(100, 5000, BLENDER)],
        };
        let live = |pid: u32| (pid == 100).then(|| id(100, 7777, BLENDER));
        let snapshot = [(100, 4, Some(7777)), (101, 100, Some(7800))];
        assert!(plan_reap(&ledger, &live, &snapshot).is_empty());
        // ... hoặc là ComfyUI riêng của tác giả (khác exe, khác giờ tạo)
        let live2 = |pid: u32| {
            (pid == 100).then(|| id(100, 7777, r"D:\ComfyUI-Rieng\python_embeded\python.exe"))
        };
        assert!(plan_reap(&ledger, &live2, &snapshot).is_empty());
    }

    #[test]
    fn same_name_but_unrecorded_process_is_never_killed() {
        // Blender tác giả tự mở: cùng exe, khác PID → không có trong sổ → không đụng
        let ledger = ChildLedger {
            owner: Some(id(9, 1, "akunarch.exe")),
            children: vec![id(100, 5000, BLENDER)],
        };
        let live = |pid: u32| (pid == 200).then(|| id(200, 6000, BLENDER));
        assert!(plan_reap(&ledger, &live, &[(200, 4, Some(6000))]).is_empty());
    }

    #[test]
    fn live_owner_session_is_left_alone() {
        let owner = id(9, 1, r"C:\Users\x\AppData\Local\Akunarch\akunarch.exe");
        let ledger = ChildLedger {
            owner: Some(owner.clone()),
            children: vec![id(100, 5000, BLENDER)],
        };
        let live = |pid: u32| match pid {
            9 => Some(owner.clone()),
            100 => Some(id(100, 5000, BLENDER)),
            _ => None,
        };
        assert!(plan_reap(&ledger, &live, &[(100, 9, Some(5000))]).is_empty());
        // Chủ chết, PID 9 bị tiến trình khác dùng lại → coi như chết → dọn
        let live2 = |pid: u32| match pid {
            9 => Some(id(9, 2, r"C:\Windows\notepad.exe")),
            100 => Some(id(100, 5000, BLENDER)),
            _ => None,
        };
        assert_eq!(
            plan_reap(&ledger, &live2, &[(100, 9, Some(5000))]),
            vec![(100, 5000)]
        );
    }

    #[test]
    fn reaps_matching_root_and_only_descendants_created_after_their_parent() {
        let ledger = ChildLedger {
            owner: Some(id(9, 1, "akunarch.exe")),
            children: vec![id(100, 5000, PY), id(300, 9000, BLENDER)], // 300 đã chết
        };
        let live = |pid: u32| (pid == 100).then(|| id(100, 5000, PY));
        let snapshot = [
            (100, 9, Some(5000)),
            (110, 100, Some(5100)), // máy chủ ComfyUI 8188 do runner bật
            (111, 110, Some(5200)), // cháu
            (120, 100, Some(4000)), // ppid trùng nhưng tạo TRƯỚC cha → con của chủ cũ PID 100 → tha
            (121, 120, Some(4100)),
            (130, 100, None),     // không mở được → không biết giờ tạo → tha
            (500, 4, Some(5300)), // ngoài cây
        ];
        let mut got = plan_reap(&ledger, &live, &snapshot);
        assert_eq!(got[0], (100, 5000), "gốc giết trước");
        got.sort();
        assert_eq!(got, vec![(100, 5000), (110, 5100), (111, 5200)]);
    }

    #[test]
    fn bug05_reaps_orphaned_grandchildren_when_wrapper_root_already_exited() {
        let ledger = ChildLedger {
            owner: Some(id(9, 1, "akunarch.exe")),
            children: vec![id(100, 5000, PY)],
        };
        // Wrapper PID 100 đã tự thoát nhưng chưa bị tái sử dụng PID → con 110 & cháu 111 vẫn phải bị thu hồi
        let live = |_pid: u32| None;
        let snapshot = [
            (110, 100, Some(5100)),
            (111, 110, Some(5200)),
            (120, 100, Some(4000)), // tạo trước 5000 → không phải con của phiên này
        ];
        let mut got = plan_reap(&ledger, &live, &snapshot);
        got.sort();
        assert_eq!(got, vec![(110, 5100), (111, 5200)]);
    }

    #[test]
    fn registry_writes_ledger_and_removes_file_when_empty() {
        let dir = std::env::temp_dir().join(format!("akunarch_child_reg_{}", std::process::id()));
        let _ = std::fs::create_dir_all(&dir);
        let path = dir.join("1-2.json");
        let mut reg = ChildRegistry {
            path: path.clone(),
            ledger: ChildLedger {
                owner: Some(id(1, 2, "akunarch.exe")),
                children: vec![],
            },
        };
        reg.add(id(100, 5000, BLENDER));
        reg.add(id(101, 5001, PY));
        let disk: ChildLedger = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
        assert_eq!(disk, reg.ledger);
        reg.remove(100, 4999); // giờ tạo khác → không gạch
        assert_eq!(reg.ledger.children.len(), 2);
        reg.remove(100, 5000);
        reg.remove(101, 5001);
        assert!(!path.exists(), "hết con thì không để lại file");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[cfg(windows)]
    fn spawn_ping(marker: &str) -> std::process::Child {
        use std::os::windows::process::CommandExt;
        std::process::Command::new(r"C:\Windows\System32\PING.EXE")
            .args(["-n", "60", marker])
            .stdout(std::process::Stdio::null())
            .creation_flags(0x0800_0000)
            .spawn()
            .unwrap()
    }

    #[cfg(windows)]
    #[test]
    fn reap_dir_kills_only_recorded_live_orphans_of_dead_sessions() {
        let dir = std::env::temp_dir().join(format!("akunarch_child_reap_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let mut orphan = spawn_ping("127.0.0.61");
        let mut bystander = spawn_ping("127.0.0.62");
        std::thread::sleep(std::time::Duration::from_millis(300));
        let orphan_id = sys::identity(orphan.id()).expect("đọc được danh tính ping");
        let mut stale = sys::identity(bystander.id()).unwrap();
        stale.created -= 1; // như PID tái sử dụng
        let me = sys::identity(std::process::id()).unwrap();
        // Phiên chết: chủ có giờ tạo khác chính tiến trình test
        let dead = ChildLedger {
            owner: Some(ProcIdentity {
                created: me.created + 1,
                ..me.clone()
            }),
            children: vec![orphan_id, stale],
        };
        std::fs::write(dir.join("dead.json"), serde_json::to_vec(&dead).unwrap()).unwrap();
        // Phiên còn sống (chính tiến trình test) ghi bystander đúng danh tính → không được đụng
        let alive = ChildLedger {
            owner: Some(me),
            children: vec![sys::identity(bystander.id()).unwrap()],
        };
        std::fs::write(dir.join("alive.json"), serde_json::to_vec(&alive).unwrap()).unwrap();
        std::fs::write(dir.join("broken.json"), b"{broken").unwrap();

        // ping (gốc) + conhost.exe con của nó (CREATE_NO_WINDOW vẫn có conhost) — cả cây
        assert!(reap_dir(&dir) >= 1);
        std::thread::sleep(std::time::Duration::from_millis(300));
        assert!(
            orphan.try_wait().unwrap().is_some(),
            "mồ côi khớp sổ phải bị giết"
        );
        assert!(
            bystander.try_wait().unwrap().is_none(),
            "PID khác giờ tạo / sổ của phiên sống không được giết"
        );
        assert!(!dir.join("dead.json").exists() && !dir.join("broken.json").exists());
        assert!(dir.join("alive.json").exists());
        let _ = bystander.kill();
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[cfg(windows)]
    #[tokio::test]
    async fn track_puts_spawned_child_into_the_app_job() {
        use windows_sys::Win32::System::JobObjects::IsProcessInJob;
        let mut cmd = tokio::process::Command::new(r"C:\Windows\System32\PING.EXE");
        cmd.args(["-n", "30", "127.0.0.64"])
            .stdout(std::process::Stdio::null())
            .kill_on_drop(true);
        let mut child = cmd.spawn().unwrap();
        let _guard = track(&child);
        let h = child.raw_handle().unwrap() as windows_sys::Win32::Foundation::HANDLE;
        let job = sys::APP_JOB
            .get()
            .and_then(|j| j.as_ref())
            .expect("job của app đã tạo")
            .0;
        let mut inside = 0;
        assert_ne!(unsafe { IsProcessInJob(h, job, &mut inside) }, 0);
        assert_ne!(
            inside, 0,
            "con do run_hidden_command bật phải nằm trong job KILL_ON_JOB_CLOSE"
        );
        let _ = child.kill().await;
    }

    #[cfg(windows)]
    #[test]
    fn closing_kill_on_close_job_kills_assigned_tree() {
        use std::os::windows::io::AsRawHandle;
        use windows_sys::Win32::Foundation::CloseHandle;
        use windows_sys::Win32::System::JobObjects::AssignProcessToJobObject;
        let job = sys::create_kill_on_close_job().expect("tạo được job");
        let mut child = spawn_ping("127.0.0.63");
        let h = child.as_raw_handle() as windows_sys::Win32::Foundation::HANDLE;
        assert_ne!(unsafe { AssignProcessToJobObject(job, h) }, 0);
        assert!(child.try_wait().unwrap().is_none());
        unsafe { CloseHandle(job) }; // như app chết: nhân đóng handle job
        std::thread::sleep(std::time::Duration::from_millis(500));
        assert!(
            child.try_wait().unwrap().is_some(),
            "đóng job phải giết tiến trình trong job"
        );
    }
}
