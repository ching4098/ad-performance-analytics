use std::collections::HashMap;
use std::fmt;
use std::fs;
use std::path::{Component, Path, PathBuf};

use serde::Deserialize;
use sha1::{Digest, Sha1};

pub const FILE: &str = "service.json";

#[derive(Clone, PartialEq, Deserialize)]
pub struct ServiceInfo {
    pub pid: u32,
    pub port: u16,
    pub token: String,
    pub service_id: String,
    pub engine: String,
    pub contract: String,
}

impl fmt::Debug for ServiceInfo {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("ServiceInfo")
            .field("pid", &self.pid)
            .field("port", &self.port)
            .field("token", &"<redacted>")
            .field("service_id", &self.service_id)
            .finish_non_exhaustive()
    }
}

pub fn parse_info(text: &str) -> Option<ServiceInfo> {
    serde_json::from_str(text).ok()
}

pub fn read_info(dir: &Path) -> Option<ServiceInfo> {
    parse_info(&fs::read_to_string(dir.join(FILE)).ok()?)
}

#[cfg(windows)]
pub fn pid_alive(pid: u32) -> bool {
    use windows_sys::Win32::Foundation::{CloseHandle, GetLastError};
    use windows_sys::Win32::System::Threading::{
        GetExitCodeProcess, OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION,
    };
    const ACCESS_DENIED: u32 = 5;
    const STILL_ACTIVE: u32 = 259;
    unsafe {
        let handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
        if handle as usize == 0 {
            return GetLastError() == ACCESS_DENIED;
        }
        let mut code = 0u32;
        let known = GetExitCodeProcess(handle, &mut code) != 0;
        CloseHandle(handle);
        !known || code == STILL_ACTIVE
    }
}

#[cfg(unix)]
pub fn pid_alive(pid: u32) -> bool {
    let Ok(pid) = i32::try_from(pid) else {
        return false;
    };
    let gone = unsafe { libc::kill(pid, 0) } != 0
        && std::io::Error::last_os_error().raw_os_error() == Some(libc::ESRCH);
    !gone
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Platform {
    Windows,
    Mac,
    Other,
}

impl Platform {
    pub const fn host() -> Self {
        if cfg!(windows) {
            Platform::Windows
        } else if cfg!(target_os = "macos") {
            Platform::Mac
        } else {
            Platform::Other
        }
    }
}

#[derive(Clone, Debug, Default)]
pub struct Vars(HashMap<String, String>);

impl Vars {
    pub fn from_process() -> Self {
        Vars(std::env::vars().collect())
    }

    #[cfg(test)]
    pub fn of<const N: usize>(pairs: [(&str, &str); N]) -> Self {
        Vars(
            pairs
                .into_iter()
                .map(|(k, v)| (k.to_string(), v.to_string()))
                .collect(),
        )
    }

    pub fn get(&self, key: &str) -> Option<&str> {
        self.0.get(key).map(String::as_str)
    }

    pub fn with_data_dir(mut self, dir: &Path) -> Self {
        self.0.remove("ADPERF_LEDGER_PATH");
        self.0.insert(
            "ADPERF_DATA_DIR".to_owned(),
            dir.to_string_lossy().into_owned(),
        );
        self
    }

    fn non_empty(&self, key: &str) -> Option<&str> {
        self.get(key).filter(|v| !v.is_empty())
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Locations {
    pub ledger: PathBuf,
    pub state_dir: PathBuf,
}

pub fn locate(platform: Platform, vars: &Vars, cwd: &Path) -> Locations {
    let configured = match (vars.get("ADPERF_LEDGER_PATH"), vars.get("ADPERF_DATA_DIR")) {
        (Some(ledger), _) => PathBuf::from(ledger),
        (None, Some(data)) => PathBuf::from(data).join("ledger.duckdb"),
        (None, None) => PathBuf::from("data").join("ledger.duckdb"),
    };
    let ledger = resolve(&configured, cwd);
    let state_dir = state_dir(platform, vars, &ledger);
    Locations { ledger, state_dir }
}

pub fn state_dir(platform: Platform, vars: &Vars, ledger: &Path) -> PathBuf {
    if let Some(dir) = vars.get("ADPERF_SERVICE_DIR") {
        return PathBuf::from(dir);
    }
    let home = || {
        let key = if platform == Platform::Windows {
            "USERPROFILE"
        } else {
            "HOME"
        };
        PathBuf::from(vars.get(key).unwrap_or_default())
    };
    let base = match platform {
        Platform::Windows => vars
            .non_empty("LOCALAPPDATA")
            .map(PathBuf::from)
            .unwrap_or_else(|| home().join("AppData").join("Local")),
        Platform::Mac => home().join("Library").join("Application Support"),
        Platform::Other => vars
            .non_empty("XDG_STATE_HOME")
            .map(PathBuf::from)
            .unwrap_or_else(|| home().join(".local").join("state")),
    };
    base.join("adperf").join(where_hash(ledger))
}

pub fn where_hash(ledger: &Path) -> String {
    let digest = Sha1::digest(ledger.to_string_lossy().as_bytes());
    digest.iter().take(4).map(|b| format!("{b:02x}")).collect()
}

pub fn resolve(path: &Path, cwd: &Path) -> PathBuf {
    let absolute = lexical(&cwd.join(path));
    let mut head = absolute.clone();
    let mut tail: Vec<std::ffi::OsString> = Vec::new();
    loop {
        if let Ok(real) = fs::canonicalize(&head) {
            let mut out = strip_verbatim(real);
            out.extend(tail.iter().rev());
            return out;
        }
        match head.file_name() {
            Some(name) => {
                tail.push(name.to_owned());
                head.pop();
            }
            None => return absolute,
        }
    }
}

fn lexical(path: &Path) -> PathBuf {
    let mut out = PathBuf::new();
    for part in path.components() {
        match part {
            Component::CurDir => {}
            Component::ParentDir => {
                if matches!(out.components().next_back(), Some(Component::Normal(_))) {
                    out.pop();
                }
            }
            other => out.push(other.as_os_str()),
        }
    }
    out
}

fn strip_verbatim(path: PathBuf) -> PathBuf {
    let text = path.to_string_lossy();
    if let Some(rest) = text.strip_prefix(r"\\?\UNC\") {
        PathBuf::from(format!(r"\\{rest}"))
    } else if let Some(rest) = text.strip_prefix(r"\\?\") {
        PathBuf::from(rest)
    } else {
        path
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde::Deserialize;

    #[derive(Deserialize)]
    struct Case {
        platform: String,
        input: String,
        resolved: String,
        digest: String,
    }

    #[derive(Deserialize)]
    struct DirCase {
        platform: String,
        local_app_data: String,
        home: String,
        xdg_state_home: String,
        ledger: String,
        dir: String,
    }

    #[derive(Deserialize)]
    struct Fixture {
        cases: Vec<Case>,
        dirs: Vec<DirCase>,
    }

    fn fixture() -> Fixture {
        let text = include_str!("../tests/fixtures/service_dir.json");
        serde_json::from_str(text).expect("fixture parses")
    }

    fn family(name: &str) -> Platform {
        match name {
            "windows" => Platform::Windows,
            "mac" => Platform::Mac,
            _ => Platform::Other,
        }
    }

    #[test]
    fn digest_matches_python_for_every_fixture_path() {
        for case in fixture().cases {
            assert_eq!(
                where_hash(Path::new(&case.resolved)),
                case.digest,
                "{}",
                case.input
            );
        }
    }

    #[test]
    fn resolve_matches_python_for_fixture_inputs_on_this_platform() {
        let host = Platform::host() == Platform::Windows;
        for case in fixture().cases {
            if (case.platform == "windows") != host {
                continue;
            }
            let got = resolve(Path::new(&case.input), Path::new("/unused"));
            assert_eq!(got, PathBuf::from(&case.resolved), "{}", case.input);
        }
    }

    #[test]
    fn state_dir_matches_python_for_every_fixture_platform() {
        for case in fixture().dirs {
            let platform = family(&case.platform);
            let vars = Vars::of([
                ("LOCALAPPDATA", case.local_app_data.as_str()),
                ("USERPROFILE", case.home.as_str()),
                ("HOME", case.home.as_str()),
                ("XDG_STATE_HOME", case.xdg_state_home.as_str()),
            ]);
            let got = state_dir(platform, &vars, Path::new(&case.ledger));
            assert_eq!(
                got.to_string_lossy().replace('\\', "/"),
                case.dir.replace('\\', "/")
            );
        }
    }

    #[test]
    fn this_process_is_alive_and_an_unused_pid_is_not() {
        assert!(pid_alive(std::process::id()));
        assert!(!pid_alive(0x7fff_fff0));
    }

    #[test]
    fn service_dir_setting_wins() {
        let vars = Vars::of([("ADPERF_SERVICE_DIR", "/run/adperf")]);
        assert_eq!(
            state_dir(Platform::Mac, &vars, Path::new("/x/ledger.duckdb")),
            PathBuf::from("/run/adperf")
        );
    }

    #[test]
    fn empty_local_app_data_falls_back_to_the_profile() {
        let vars = Vars::of([("LOCALAPPDATA", ""), ("USERPROFILE", "C:/Users/me")]);
        let got = state_dir(Platform::Windows, &vars, Path::new("C:/d/ledger.duckdb"));
        assert!(got.starts_with("C:/Users/me/AppData/Local/adperf"));
    }

    #[test]
    fn a_given_data_dir_beats_a_ledger_path_in_the_environment() {
        let vars = Vars::of([("ADPERF_LEDGER_PATH", "/srv/other.duckdb")])
            .with_data_dir(Path::new("/srv/chosen"));
        let ledger = locate(Platform::Other, &vars, Path::new("/work")).ledger;
        assert!(
            ledger
                .to_string_lossy()
                .replace('\\', "/")
                .ends_with("/srv/chosen/ledger.duckdb")
        );
    }

    #[test]
    fn ledger_comes_from_path_then_data_dir_then_default() {
        let cwd = Path::new("/work");
        let none = Vars::default();
        let data = Vars::of([("ADPERF_DATA_DIR", "/srv/data")]);
        let both = Vars::of([
            ("ADPERF_DATA_DIR", "/srv/data"),
            ("ADPERF_LEDGER_PATH", "/srv/other.duckdb"),
        ]);
        let plain = |p: PathBuf| p.to_string_lossy().replace('\\', "/");
        assert!(
            plain(locate(Platform::Other, &none, cwd).ledger).ends_with("/work/data/ledger.duckdb")
        );
        assert!(
            plain(locate(Platform::Other, &data, cwd).ledger).ends_with("/srv/data/ledger.duckdb")
        );
        assert!(plain(locate(Platform::Other, &both, cwd).ledger).ends_with("/srv/other.duckdb"));
    }

    #[test]
    fn service_json_parses_and_hides_the_token() {
        let text = r#"{"pid":7,"port":5123,"token":"s3cret","service_id":"abc","engine":"0.1.0","contract":"1.7.0","later":true}"#;
        let info = parse_info(text).expect("parses");
        assert_eq!((info.pid, info.port), (7, 5123));
        assert_eq!(info.contract, "1.7.0");
        assert!(!format!("{info:?}").contains("s3cret"));
    }

    #[test]
    fn broken_service_json_is_none() {
        assert!(parse_info("").is_none());
        assert!(parse_info("{}").is_none());
        assert!(parse_info(r#"{"pid":"x"}"#).is_none());
    }
}
