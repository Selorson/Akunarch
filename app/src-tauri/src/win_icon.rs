//! Khóa biểu tượng cửa sổ và thanh Taskbar trên Windows 10/11 cho Akunarch.
//!
//! Giải quyết triệt để lỗi mất biểu tượng (hiện hình tờ giấy trắng dưới Taskbar Windows 11)
//! do `tao` gọi `WM_SETICON(ICON_BIG, 0)` hoặc Explorer kẹt bộ đệm biểu tượng sau khi Hot-Swap / NSIS ghi đè:
//! 1. Trích sẵn `app-icon-v2.ico` ra `%LOCALAPPDATA%\Akunarch\` (kiểm tra kích thước & chữ ký tệp).
//! 2. Đặt `SetCurrentProcessExplicitAppUserModelID("Selorson.Akunarch.Studio")` và đăng ký `IconUri` trong `HKCU`.
//! 3. Gán trực tiếp `window.set_icon`, `WM_SETICON`, `SetClassLongPtrW(GCLP_HICON/SM)` và
//!    `SHGetPropertyStoreForWindow` (`PKEY_AppUserModel_ID` + `PKEY_AppUserModel_RelaunchIconResource`) lên `HWND`.
//! 4. Tự chữa lành `IconLocation` + `AppUserModelID` cho mọi lối tắt `Akunarch.lnk` (Start Menu, Desktop, Taskbar)
//!    rồi báo `SHChangeNotify` để Explorer cập nhật tức thì.

#[cfg(windows)]
mod imp {
    use std::ffi::{c_void, OsStr};
    use std::os::windows::ffi::OsStrExt;
    use std::path::{Path, PathBuf};

    use tauri::Manager;

    pub const APP_AUMID: &str = "Selorson.Akunarch.Studio";
    const LEGACY_AUMID: &str = "vn.selorson.akunarch";
    pub const APP_DISPLAY_NAME: &str = "Akunarch";
    const APP_ICON_ICO: &[u8] = include_bytes!("../icons/icon.ico");
    const ICON_FILENAME: &str = "app-icon-v2.ico";

    const IMAGE_ICON: u32 = 1;
    const LR_DEFAULTSIZE: u32 = 0x0000_0040;
    const LR_LOADFROMFILE: u32 = 0x0000_0010;
    const LR_SHARED: u32 = 0x0000_8000;
    const WM_SETICON: u32 = 0x0080;
    const ICON_SMALL: usize = 0;
    const ICON_BIG: usize = 1;
    const GCLP_HICON: i32 = -14;
    const GCLP_HICONSM: i32 = -34;

    const HKEY_CURRENT_USER: isize = -2147483647i32 as isize;
    const KEY_WRITE: u32 = 0x0002_0006;
    const REG_SZ: u32 = 1;

    const SHCNE_UPDATEITEM: i32 = 0x0000_2000;
    const SHCNE_ASSOCCHANGED: i32 = 0x0800_0000;
    const SHCNF_IDLIST: u32 = 0x0000;
    const SHCNF_PATHW: u32 = 0x0005;
    const SHCNF_FLUSHNOWAIT: u32 = 0x2000;

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct Guid {
        data1: u32,
        data2: u16,
        data3: u16,
        data4: [u8; 8],
    }

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct PropertyKey {
        fmtid: Guid,
        pid: u32,
    }

    #[repr(C)]
    struct PropVariant {
        vt: u16,
        w_reserved1: u16,
        w_reserved2: u16,
        w_reserved3: u16,
        data1: usize,
        data2: usize,
    }

    const CLSID_SHELL_LINK: Guid = Guid {
        data1: 0x0002_1401,
        data2: 0x0000,
        data3: 0x0000,
        data4: [0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46],
    };
    const IID_ISHELL_LINK_W: Guid = Guid {
        data1: 0x0002_14F9,
        data2: 0x0000,
        data3: 0x0000,
        data4: [0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46],
    };
    const IID_IPERSIST_FILE: Guid = Guid {
        data1: 0x0000_010B,
        data2: 0x0000,
        data3: 0x0000,
        data4: [0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46],
    };
    const IID_IPROPERTY_STORE: Guid = Guid {
        data1: 0x886D_8EEB,
        data2: 0x8CF2,
        data3: 0x4446,
        data4: [0x8D, 0x02, 0xCD, 0xBA, 0x1D, 0xBD, 0xCF, 0x99],
    };

    const AUMID_FMTID: Guid = Guid {
        data1: 0x9F4C_2855,
        data2: 0x9F79,
        data3: 0x4B39,
        data4: [0xA8, 0xD0, 0xE1, 0xD4, 0x2D, 0xE1, 0xD5, 0xF3],
    };
    const PKEY_RELAUNCH_ICON: PropertyKey = PropertyKey {
        fmtid: AUMID_FMTID,
        pid: 3,
    };
    const PKEY_RELAUNCH_DISPLAY_NAME: PropertyKey = PropertyKey {
        fmtid: AUMID_FMTID,
        pid: 4,
    };
    const PKEY_APP_USER_MODEL_ID: PropertyKey = PropertyKey {
        fmtid: AUMID_FMTID,
        pid: 5,
    };

    #[repr(C)]
    struct IPersistFileVtbl {
        query_interface: unsafe extern "system" fn(*mut c_void, *const Guid, *mut *mut c_void) -> i32,
        _add_ref: unsafe extern "system" fn(*mut c_void) -> u32,
        release: unsafe extern "system" fn(*mut c_void) -> u32,
        _get_class_id: unsafe extern "system" fn(*mut c_void, *mut Guid) -> i32,
        _is_dirty: unsafe extern "system" fn(*mut c_void) -> i32,
        load: unsafe extern "system" fn(*mut c_void, *const u16, u32) -> i32,
        save: unsafe extern "system" fn(*mut c_void, *const u16, i32) -> i32,
        _save_completed: unsafe extern "system" fn(*mut c_void, *const u16) -> i32,
        _get_cur_file: unsafe extern "system" fn(*mut c_void, *mut *mut u16) -> i32,
    }

    #[repr(C)]
    struct IPersistFile {
        lp_vtbl: *const IPersistFileVtbl,
    }

    #[repr(C)]
    struct IShellLinkWVtbl {
        query_interface: unsafe extern "system" fn(*mut c_void, *const Guid, *mut *mut c_void) -> i32,
        _add_ref: unsafe extern "system" fn(*mut c_void) -> u32,
        release: unsafe extern "system" fn(*mut c_void) -> u32,
        _get_path: unsafe extern "system" fn(*mut c_void, *mut u16, i32, *mut c_void, u32) -> i32,
        _get_id_list: unsafe extern "system" fn(*mut c_void, *mut *mut c_void) -> i32,
        _set_id_list: unsafe extern "system" fn(*mut c_void, *const c_void) -> i32,
        _get_description: unsafe extern "system" fn(*mut c_void, *mut u16, i32) -> i32,
        _set_description: unsafe extern "system" fn(*mut c_void, *const u16) -> i32,
        _get_working_directory: unsafe extern "system" fn(*mut c_void, *mut u16, i32) -> i32,
        _set_working_directory: unsafe extern "system" fn(*mut c_void, *const u16) -> i32,
        _get_arguments: unsafe extern "system" fn(*mut c_void, *mut u16, i32) -> i32,
        _set_arguments: unsafe extern "system" fn(*mut c_void, *const u16) -> i32,
        _get_hotkey: unsafe extern "system" fn(*mut c_void, *mut u16) -> i32,
        _set_hotkey: unsafe extern "system" fn(*mut c_void, u16) -> i32,
        _get_show_cmd: unsafe extern "system" fn(*mut c_void, *mut i32) -> i32,
        _set_show_cmd: unsafe extern "system" fn(*mut c_void, i32) -> i32,
        get_icon_location: unsafe extern "system" fn(*mut c_void, *mut u16, i32, *mut i32) -> i32,
        set_icon_location: unsafe extern "system" fn(*mut c_void, *const u16, i32) -> i32,
    }

    #[repr(C)]
    struct IShellLinkW {
        lp_vtbl: *const IShellLinkWVtbl,
    }

    #[repr(C)]
    struct IPropertyStoreVtbl {
        _query_interface: unsafe extern "system" fn(*mut c_void, *const Guid, *mut *mut c_void) -> i32,
        _add_ref: unsafe extern "system" fn(*mut c_void) -> u32,
        release: unsafe extern "system" fn(*mut c_void) -> u32,
        _get_count: unsafe extern "system" fn(*mut c_void, *mut u32) -> i32,
        _get_at: unsafe extern "system" fn(*mut c_void, u32, *mut PropertyKey) -> i32,
        get_value: unsafe extern "system" fn(*mut c_void, *const PropertyKey, *mut PropVariant) -> i32,
        set_value: unsafe extern "system" fn(*mut c_void, *const PropertyKey, *const PropVariant) -> i32,
        commit: unsafe extern "system" fn(*mut c_void, ) -> i32,
    }

    #[repr(C)]
    struct IPropertyStore {
        lp_vtbl: *const IPropertyStoreVtbl,
    }

    #[link(name = "shell32")]
    unsafe extern "system" {
        fn SetCurrentProcessExplicitAppUserModelID(app_id: *const u16) -> i32;
        fn SHGetPropertyStoreForWindow(
            hwnd: *mut c_void,
            riid: *const Guid,
            ppv: *mut *mut c_void,
        ) -> i32;
        fn SHChangeNotify(
            w_event_id: i32,
            u_flags: u32,
            dw_item1: *const c_void,
            dw_item2: *const c_void,
        );
    }

    #[link(name = "ole32")]
    unsafe extern "system" {
        fn CoInitializeEx(pv_reserved: *const c_void, dw_co_init: u32) -> i32;
        fn CoUninitialize();
        fn CoCreateInstance(
            rclsid: *const Guid,
            p_unk_outer: *mut c_void,
            dw_cls_context: u32,
            riid: *const Guid,
            ppv: *mut *mut c_void,
        ) -> i32;
        fn PropVariantClear(pvar: *mut PropVariant) -> i32;
    }

    #[link(name = "advapi32")]
    unsafe extern "system" {
        fn RegCreateKeyExW(
            h_key: isize,
            lp_sub_key: *const u16,
            reserved: u32,
            lp_class: *const u16,
            dw_options: u32,
            sam_desired: u32,
            lp_security_attributes: *const c_void,
            phk_result: *mut isize,
            lpdw_disposition: *mut u32,
        ) -> i32;
        fn RegSetValueExW(
            h_key: isize,
            lp_value_name: *const u16,
            reserved: u32,
            dw_type: u32,
            lp_data: *const u8,
            cb_data: u32,
        ) -> i32;
        fn RegCloseKey(h_key: isize) -> i32;
    }

    #[link(name = "user32")]
    unsafe extern "system" {
        fn LoadImageW(
            h_inst: *mut c_void,
            name: *const u16,
            type_: u32,
            cx: i32,
            cy: i32,
            fu_load: u32,
        ) -> *mut c_void;
        fn SendMessageW(hwnd: *mut c_void, msg: u32, w_param: usize, l_param: isize) -> isize;
        fn SetClassLongPtrW(hwnd: *mut c_void, n_index: i32, dw_new_long: isize) -> usize;
    }

    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetModuleHandleW(lp_module_name: *const u16) -> *mut c_void;
    }

    fn wide_null<S: AsRef<OsStr>>(s: S) -> Vec<u16> {
        s.as_ref().encode_wide().chain(std::iter::once(0)).collect()
    }

    pub fn ensure_icon_file_in(dir: &Path) -> Option<PathBuf> {
        let ico_path = dir.join(ICON_FILENAME);
        let needs_write = match std::fs::read(&ico_path) {
            Ok(existing) => existing != APP_ICON_ICO,
            Err(_) => true,
        };
        if needs_write {
            std::fs::create_dir_all(dir).ok()?;
            std::fs::write(&ico_path, APP_ICON_ICO).ok()?;
        }
        ico_path.is_file().then_some(ico_path)
    }

    pub fn ensure_default_icon_file() -> Option<PathBuf> {
        let base = std::env::var_os("LOCALAPPDATA")?;
        ensure_icon_file_in(&PathBuf::from(base).join("Akunarch"))
    }

    pub fn register_aumid_registry(aumid: &str, display_name: &str, ico_path: &Path) {
        let subkey = wide_null(format!(r"Software\Classes\AppUserModelId\{aumid}"));
        let mut hkey: isize = 0;
        let mut disp: u32 = 0;
        unsafe {
            if RegCreateKeyExW(
                HKEY_CURRENT_USER,
                subkey.as_ptr(),
                0,
                std::ptr::null(),
                0,
                KEY_WRITE,
                std::ptr::null(),
                &mut hkey,
                &mut disp,
            ) == 0
                && hkey != 0
            {
                let name_val = wide_null("DisplayName");
                let name_data = wide_null(display_name);
                let _ = RegSetValueExW(
                    hkey,
                    name_val.as_ptr(),
                    0,
                    REG_SZ,
                    name_data.as_ptr() as *const u8,
                    (name_data.len() * 2) as u32,
                );

                let uri_val = wide_null("IconUri");
                let uri_data = wide_null(ico_path.as_os_str());
                let _ = RegSetValueExW(
                    hkey,
                    uri_val.as_ptr(),
                    0,
                    REG_SZ,
                    uri_data.as_ptr() as *const u8,
                    (uri_data.len() * 2) as u32,
                );
                let _ = RegCloseKey(hkey);
            }
        }
    }

    unsafe fn set_prop_string(raw_ps: *mut c_void, key: &PropertyKey, value: &str) -> bool {
        let ps = raw_ps as *mut IPropertyStore;
        let wval = wide_null(value);
        let pv = PropVariant {
            vt: 31,
            w_reserved1: 0,
            w_reserved2: 0,
            w_reserved3: 0,
            data1: wval.as_ptr() as usize,
            data2: 0,
        };
        unsafe { ((*(*ps).lp_vtbl).set_value)(raw_ps, key, &pv) >= 0 }
    }

    unsafe fn read_prop_string(raw_ps: *mut c_void, key: &PropertyKey) -> Option<String> {
        let ps = raw_ps as *mut IPropertyStore;
        unsafe {
            let mut pv: PropVariant = std::mem::zeroed();
            if ((*(*ps).lp_vtbl).get_value)(raw_ps, key, &mut pv) < 0 {
                return None;
            }
            let out = if pv.vt == 31 && pv.data1 != 0 {
                let ptr = pv.data1 as *const u16;
                let mut len = 0usize;
                while *ptr.add(len) != 0 && len < 520 {
                    len += 1;
                }
                Some(String::from_utf16_lossy(std::slice::from_raw_parts(ptr, len)))
            } else {
                None
            };
            let _ = PropVariantClear(&mut pv);
            out
        }
    }

    pub fn heal_shortcut(lnk_path: &Path, expected_aumid: &str, ico_path: &Path) -> Result<bool, String> {
        let ico_str = ico_path.to_string_lossy().to_string();
        let relaunch_icon = format!("{ico_str},0");

        unsafe {
            let hr_init = CoInitializeEx(std::ptr::null(), 0x2);
            let should_uninit = hr_init >= 0;

            let result = (|| -> Result<bool, String> {
                let mut raw_sl: *mut c_void = std::ptr::null_mut();
                let hr = CoCreateInstance(
                    &CLSID_SHELL_LINK,
                    std::ptr::null_mut(),
                    1,
                    &IID_ISHELL_LINK_W,
                    &mut raw_sl,
                );
                if hr < 0 || raw_sl.is_null() {
                    return Err(format!("CoCreateInstance(IShellLinkW) thất bại: 0x{hr:08x}"));
                }
                let sl = raw_sl as *mut IShellLinkW;

                let mut raw_pf: *mut c_void = std::ptr::null_mut();
                let hr_pf = ((*(*sl).lp_vtbl).query_interface)(raw_sl, &IID_IPERSIST_FILE, &mut raw_pf);
                if hr_pf < 0 || raw_pf.is_null() {
                    ((*(*sl).lp_vtbl).release)(raw_sl);
                    return Err(format!("QueryInterface(IPersistFile) thất bại: 0x{hr_pf:08x}"));
                }
                let pf = raw_pf as *mut IPersistFile;

                let wpath = wide_null(lnk_path.as_os_str());
                let hr_load = ((*(*pf).lp_vtbl).load)(raw_pf, wpath.as_ptr(), 2);
                if hr_load < 0 {
                    ((*(*pf).lp_vtbl).release)(raw_pf);
                    ((*(*sl).lp_vtbl).release)(raw_sl);
                    return Err(format!("IPersistFile::Load thất bại: 0x{hr_load:08x}"));
                }

                let mut icon_buf = [0u16; 520];
                let mut icon_idx: i32 = 0;
                let mut icon_matches = false;
                if ((*(*sl).lp_vtbl).get_icon_location)(raw_sl, icon_buf.as_mut_ptr(), 520, &mut icon_idx) >= 0 {
                    let len = icon_buf.iter().position(|&c| c == 0).unwrap_or(icon_buf.len());
                    let cur_icon = String::from_utf16_lossy(&icon_buf[..len]);
                    icon_matches = cur_icon.eq_ignore_ascii_case(&ico_str) && icon_idx == 0;
                }

                let mut raw_ps: *mut c_void = std::ptr::null_mut();
                let hr_ps = ((*(*sl).lp_vtbl).query_interface)(raw_sl, &IID_IPROPERTY_STORE, &mut raw_ps);
                if hr_ps < 0 || raw_ps.is_null() {
                    ((*(*pf).lp_vtbl).release)(raw_pf);
                    ((*(*sl).lp_vtbl).release)(raw_sl);
                    return Err(format!("QueryInterface(IPropertyStore) thất bại: 0x{hr_ps:08x}"));
                }
                let ps = raw_ps as *mut IPropertyStore;

                let aumid_matches = read_prop_string(raw_ps, &PKEY_APP_USER_MODEL_ID)
                    .is_some_and(|s| s == expected_aumid);
                let relaunch_matches = read_prop_string(raw_ps, &PKEY_RELAUNCH_ICON)
                    .is_some_and(|s| s.eq_ignore_ascii_case(&relaunch_icon));

                if icon_matches && aumid_matches && relaunch_matches {
                    ((*(*ps).lp_vtbl).release)(raw_ps);
                    ((*(*pf).lp_vtbl).release)(raw_pf);
                    ((*(*sl).lp_vtbl).release)(raw_sl);
                    return Ok(false);
                }

                let wico = wide_null(&ico_str);
                let _ = ((*(*sl).lp_vtbl).set_icon_location)(raw_sl, wico.as_ptr(), 0);
                let ok_aumid = set_prop_string(raw_ps, &PKEY_APP_USER_MODEL_ID, expected_aumid);
                let ok_relaunch = set_prop_string(raw_ps, &PKEY_RELAUNCH_ICON, &relaunch_icon);
                let _ = set_prop_string(raw_ps, &PKEY_RELAUNCH_DISPLAY_NAME, APP_DISPLAY_NAME);
                let hr_commit = ((*(*ps).lp_vtbl).commit)(raw_ps);
                let hr_save = if ok_aumid && ok_relaunch && hr_commit >= 0 {
                    ((*(*pf).lp_vtbl).save)(raw_pf, wpath.as_ptr(), 1)
                } else {
                    -1
                };

                ((*(*ps).lp_vtbl).release)(raw_ps);
                ((*(*pf).lp_vtbl).release)(raw_pf);
                ((*(*sl).lp_vtbl).release)(raw_sl);

                if hr_save < 0 {
                    return Err("Không lưu lại được tệp lối tắt .lnk".to_string());
                }

                SHChangeNotify(
                    SHCNE_UPDATEITEM,
                    SHCNF_PATHW | SHCNF_FLUSHNOWAIT,
                    wpath.as_ptr() as *const c_void,
                    std::ptr::null(),
                );
                Ok(true)
            })();

            if should_uninit {
                CoUninitialize();
            }
            result
        }
    }

    pub fn init_process_and_shell() {
        let w_aumid = wide_null(APP_AUMID);
        unsafe {
            let _ = SetCurrentProcessExplicitAppUserModelID(w_aumid.as_ptr());
        }

        let Some(ico_path) = ensure_default_icon_file() else {
            return;
        };
        register_aumid_registry(APP_AUMID, APP_DISPLAY_NAME, &ico_path);
        register_aumid_registry(LEGACY_AUMID, APP_DISPLAY_NAME, &ico_path);

        std::thread::spawn(move || {
            let mut candidates: Vec<PathBuf> = Vec::new();
            if let Some(appdata) = std::env::var_os("APPDATA") {
                let base = PathBuf::from(appdata);
                candidates.push(base.join(r"Microsoft\Windows\Start Menu\Programs\Akunarch.lnk"));
                candidates.push(base.join(r"Microsoft\Windows\Start Menu\Programs\Akunarch\Akunarch.lnk"));
                candidates.push(
                    base.join(r"Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\Akunarch.lnk"),
                );
            }
            if let Some(profile) = std::env::var_os("USERPROFILE") {
                candidates.push(PathBuf::from(profile).join(r"Desktop\Akunarch.lnk"));
            }

            let mut changed = false;
            for lnk in &candidates {
                if lnk.is_file() && heal_shortcut(lnk, APP_AUMID, &ico_path).unwrap_or(false) {
                    changed = true;
                }
            }
            if changed {
                unsafe {
                    SHChangeNotify(
                        SHCNE_ASSOCCHANGED,
                        SHCNF_IDLIST | SHCNF_FLUSHNOWAIT,
                        std::ptr::null(),
                        std::ptr::null(),
                    );
                }
            }
        });
    }

    pub fn apply_to_window(window: &tauri::WebviewWindow) {
        if let Some(icon) = window.app_handle().default_window_icon().cloned() {
            let _ = window.set_icon(icon);
        }
        let Ok(hwnd) = window.hwnd() else {
            return;
        };
        let raw_hwnd = hwnd.0;
        let ico_path = ensure_default_icon_file();

        unsafe {
            let hinst = GetModuleHandleW(std::ptr::null());
            let res_id = 32512usize as *const u16;

            let mut big = LoadImageW(hinst, res_id, IMAGE_ICON, 256, 256, LR_SHARED);
            let mut small = LoadImageW(hinst, res_id, IMAGE_ICON, 32, 32, LR_SHARED);

            if let Some(ref p) = ico_path {
                let wp = wide_null(p.as_os_str());
                if big.is_null() {
                    big = LoadImageW(
                        std::ptr::null_mut(),
                        wp.as_ptr(),
                        IMAGE_ICON,
                        256,
                        256,
                        LR_LOADFROMFILE | LR_SHARED,
                    );
                }
                if small.is_null() {
                    small = LoadImageW(
                        std::ptr::null_mut(),
                        wp.as_ptr(),
                        IMAGE_ICON,
                        32,
                        32,
                        LR_LOADFROMFILE | LR_SHARED,
                    );
                }
            }
            if big.is_null() {
                big = LoadImageW(hinst, res_id, IMAGE_ICON, 0, 0, LR_DEFAULTSIZE | LR_SHARED);
            }
            if small.is_null() {
                small = LoadImageW(hinst, res_id, IMAGE_ICON, 0, 0, LR_DEFAULTSIZE | LR_SHARED);
            }

            if !big.is_null() {
                let _ = SendMessageW(raw_hwnd, WM_SETICON, ICON_BIG, big as isize);
                let _ = SetClassLongPtrW(raw_hwnd, GCLP_HICON, big as isize);
            }
            if !small.is_null() {
                let _ = SendMessageW(raw_hwnd, WM_SETICON, ICON_SMALL, small as isize);
                let _ = SetClassLongPtrW(raw_hwnd, GCLP_HICONSM, small as isize);
            }

            if let Some(ref p) = ico_path {
                let mut raw_ps: *mut c_void = std::ptr::null_mut();
                if SHGetPropertyStoreForWindow(raw_hwnd, &IID_IPROPERTY_STORE, &mut raw_ps) >= 0
                    && !raw_ps.is_null()
                {
                    let ps = raw_ps as *mut IPropertyStore;
                    let relaunch_icon = format!("{},0", p.to_string_lossy());
                    let _ = set_prop_string(raw_ps, &PKEY_APP_USER_MODEL_ID, APP_AUMID);
                    let _ = set_prop_string(raw_ps, &PKEY_RELAUNCH_ICON, &relaunch_icon);
                    let _ = set_prop_string(raw_ps, &PKEY_RELAUNCH_DISPLAY_NAME, APP_DISPLAY_NAME);
                    let _ = ((*(*ps).lp_vtbl).commit)(raw_ps);
                    ((*(*ps).lp_vtbl).release)(raw_ps);
                }
            }
        }
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn extracts_akunarch_ico_and_heals_shortcut_idempotently() {
            let tmp = std::env::temp_dir().join(format!("akunarch-icon-test-{}", std::process::id()));
            let _ = std::fs::remove_dir_all(&tmp);
            std::fs::create_dir_all(&tmp).unwrap();

            let ico = ensure_icon_file_in(&tmp).expect("phải trích xuất được app-icon-v2.ico");
            assert!(ico.metadata().unwrap().len() > 1000);

            let lnk = tmp.join("Akunarch-Test.lnk");
            unsafe {
                let hr_init = CoInitializeEx(std::ptr::null(), 0x2);
                let mut raw_sl: *mut c_void = std::ptr::null_mut();
                assert!(
                    CoCreateInstance(
                        &CLSID_SHELL_LINK,
                        std::ptr::null_mut(),
                        1,
                        &IID_ISHELL_LINK_W,
                        &mut raw_sl
                    ) >= 0
                );
                let sl = raw_sl as *mut IShellLinkW;
                let mut raw_pf: *mut c_void = std::ptr::null_mut();
                assert!(((*(*sl).lp_vtbl).query_interface)(raw_sl, &IID_IPERSIST_FILE, &mut raw_pf) >= 0);
                let pf = raw_pf as *mut IPersistFile;
                let wlnk = wide_null(lnk.as_os_str());
                assert!(((*(*pf).lp_vtbl).save)(raw_pf, wlnk.as_ptr(), 1) >= 0);
                ((*(*pf).lp_vtbl).release)(raw_pf);
                ((*(*sl).lp_vtbl).release)(raw_sl);
                if hr_init >= 0 {
                    CoUninitialize();
                }
            }

            assert!(heal_shortcut(&lnk, APP_AUMID, &ico).expect("lần đầu phải sửa .lnk"));
            assert!(!heal_shortcut(&lnk, APP_AUMID, &ico).expect("lần hai đã khớp sẵn"));

            let _ = std::fs::remove_dir_all(&tmp);
        }
    }
}

#[cfg(windows)]
pub fn init_process_and_shell() {
    imp::init_process_and_shell();
}

#[cfg(not(windows))]
pub fn init_process_and_shell() {}

#[cfg(windows)]
pub fn apply_to_window(window: &tauri::WebviewWindow) {
    imp::apply_to_window(window);
}

#[cfg(not(windows))]
pub fn apply_to_window(_window: &tauri::WebviewWindow) {}
