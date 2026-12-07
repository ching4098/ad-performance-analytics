use std::fs::{self, File};
use std::io;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

use serde::Serialize;

use crate::service::{self, Probe, SUPPORTED_MAJOR};
use crate::state::{self, ServiceInfo};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Step {
    Looking,
    Launching,
    Opening,
}

#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Failure {
    DataInUse {
        pid: Option<u32>,
        port: Option<u16>,
        line: String,
    },
    EngineMissing {
        command: String,
        reason: String,
    },
    EngineExited {
        code: Option<i32>,
        line: String,
    },
    ContractMismatch {
        engine_contract: String,
        supported_major: u32,
    },
    TimedOut {
        waited_secs: u64,
        line: String,
    },
}

#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(tag = "state", rename_all = "snake_case")]
pub enum Startup {
    Starting { step: Step },
    Running { engine: String, contract: String },
    Failed { failure: Failure },
}

pub trait Launched {
    fn exit_code(&mut self) -> Option<Option<i32>>;
    fn stop(&mut self);
    fn error_line(&self) -> String;
}

pub trait Launcher {
    fn describe(&self) -> String;
    fn launch(&self) -> io::Result<Box<dyn Launched>>;
}

pub struct Settings {
    pub state_dir: PathBuf,
    pub timeout: Duration,
    pub interval: Duration,
    pub probe_timeout: Duration,
}

fn contract_ok(contract: &str) -> Result<(), Failure> {
    if service::major(contract) == Some(SUPPORTED_MAJOR) {
        Ok(())
    } else {
        Err(Failure::ContractMismatch {
            engine_contract: contract.to_string(),
            supported_major: SUPPORTED_MAJOR,
        })
    }
}

fn live(settings: &Settings) -> Option<(ServiceInfo, service::Hello)> {
    let info = state::read_info(&settings.state_dir)?;
    if !state::pid_alive(info.pid) {
        return None;
    }
    match service::probe(&info, settings.probe_timeout) {
        Probe::Up(hello) => Some((info, hello)),
        Probe::Stale | Probe::Busy | Probe::Foreign => None,
    }
}

fn running(
    info: ServiceInfo,
    hello: &service::Hello,
    connected: &mut dyn FnMut(&ServiceInfo),
    report: &mut dyn FnMut(Startup),
) -> Option<ServiceInfo> {
    match contract_ok(&hello.contract) {
        Ok(()) => {
            connected(&info);
            report(Startup::Running {
                engine: hello.engine.clone(),
                contract: hello.contract.clone(),
            });
            Some(info)
        }
        Err(failure) => {
            report(Startup::Failed { failure });
            None
        }
    }
}

pub fn parse_in_use(line: &str) -> Option<(Option<u32>, Option<u16>)> {
    let (_, who) = line.split_once(" is in use by ")?;
    let after = |marker: &str| {
        who.split_once(marker)
            .and_then(|(_, rest)| rest.split_whitespace().next())
            .and_then(|n| {
                n.trim_end_matches(|c: char| !c.is_ascii_digit())
                    .parse()
                    .ok()
            })
    };
    Some((after("pid "), after("port ").map(|p: u32| p as u16)))
}

fn exit_failure(code: Option<i32>, line: String) -> Failure {
    match parse_in_use(&line) {
        Some((pid, port)) => Failure::DataInUse { pid, port, line },
        None => Failure::EngineExited { code, line },
    }
}

pub fn run(
    settings: &Settings,
    launcher: &dyn Launcher,
    connected: &mut dyn FnMut(&ServiceInfo),
    report: &mut dyn FnMut(Startup),
) -> Option<ServiceInfo> {
    report(Startup::Starting {
        step: Step::Looking,
    });
    if let Some((info, hello)) = live(settings) {
        return running(info, &hello, connected, report);
    }
    report(Startup::Starting {
        step: Step::Launching,
    });
    let mut child = match launcher.launch() {
        Ok(child) => child,
        Err(error) => {
            report(Startup::Failed {
                failure: Failure::EngineMissing {
                    command: launcher.describe(),
                    reason: error.to_string(),
                },
            });
            return None;
        }
    };
    let started = Instant::now();
    let mut opening = false;
    loop {
        if let Some(code) = child.exit_code() {
            report(Startup::Failed {
                failure: exit_failure(code, child.error_line()),
            });
            return None;
        }
        if let Some((info, hello)) = live(settings) {
            return running(info, &hello, connected, report);
        }
        if !opening && settings.state_dir.join(state::FILE).exists() {
            opening = true;
            report(Startup::Starting {
                step: Step::Opening,
            });
        }
        if started.elapsed() >= settings.timeout {
            child.stop();
            report(Startup::Failed {
                failure: Failure::TimedOut {
                    waited_secs: settings.timeout.as_secs(),
                    line: child.error_line(),
                },
            });
            return None;
        }
        thread::sleep(settings.interval);
    }
}

pub struct ServeProcess {
    pub program: PathBuf,
    pub ledger: PathBuf,
    pub service_dir: Option<PathBuf>,
    pub origins: Vec<String>,
    pub log: PathBuf,
}

struct Running {
    child: Child,
    log: PathBuf,
}

impl Launched for Running {
    fn exit_code(&mut self) -> Option<Option<i32>> {
        self.child
            .try_wait()
            .ok()
            .flatten()
            .map(|status| status.code())
    }

    fn stop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }

    fn error_line(&self) -> String {
        last_error_line(&self.log)
    }
}

pub fn last_error_line(log: &Path) -> String {
    let text = fs::read_to_string(log).unwrap_or_default();
    let lines: Vec<&str> = text
        .lines()
        .map(str::trim)
        .filter(|l| !l.is_empty())
        .collect();
    lines
        .iter()
        .rev()
        .find(|l| l.starts_with("error:"))
        .or(lines.last())
        .map(|l| (*l).to_string())
        .unwrap_or_default()
}

impl Launcher for ServeProcess {
    fn describe(&self) -> String {
        format!("{} serve", self.program.display())
    }

    fn launch(&self) -> io::Result<Box<dyn Launched>> {
        let out = File::create(&self.log)?;
        let err = out.try_clone()?;
        let origins = format!(
            "[{}]",
            self.origins
                .iter()
                .map(|o| format!("\"{o}\""))
                .collect::<Vec<_>>()
                .join(",")
        );
        let mut command = Command::new(&self.program);
        command
            .arg("serve")
            .env("ADPERF_LEDGER_PATH", &self.ledger)
            .env("ADPERF_SERVICE_ORIGINS", origins)
            .stdin(Stdio::null())
            .stdout(out)
            .stderr(err);
        if let Some(dir) = &self.service_dir {
            command.env("ADPERF_SERVICE_DIR", dir);
        }
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            command.creation_flags(0x0800_0000);
        }
        let child = command.spawn()?;
        Ok(Box::new(Running {
            child,
            log: self.log.clone(),
        }))
    }
}

pub const ENGINE_NAME: &str = "adperf-engine";

pub fn engine_program(vars: &state::Vars, manifest_dir: &Path) -> PathBuf {
    let beside = std::env::current_exe()
        .ok()
        .and_then(|exe| exe.parent().map(Path::to_path_buf));
    find_engine(vars, beside.as_deref(), manifest_dir)
}

fn find_engine(vars: &state::Vars, beside: Option<&Path>, manifest_dir: &Path) -> PathBuf {
    if let Some(program) = vars.get("ADPERF_SERVE_CMD").filter(|p| !p.is_empty()) {
        return PathBuf::from(program);
    }
    let file = format!("{ENGINE_NAME}{}", std::env::consts::EXE_SUFFIX);
    let next_to_binary = beside.map(|dir| dir.join(&file));
    let scripts = if cfg!(windows) { "Scripts" } else { "bin" };
    let in_checkout = manifest_dir
        .ancestors()
        .map(|dir| dir.join(".venv").join(scripts).join(&file));
    next_to_binary
        .into_iter()
        .chain(in_checkout)
        .find(|candidate| candidate.is_file())
        .unwrap_or_else(|| PathBuf::from(ENGINE_NAME))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::service::fake::FakeService;
    use std::cell::RefCell;
    use std::rc::Rc;

    fn settings(dir: &Path) -> Settings {
        Settings {
            state_dir: dir.to_path_buf(),
            timeout: Duration::from_millis(1500),
            interval: Duration::from_millis(10),
            probe_timeout: Duration::from_secs(2),
        }
    }

    fn record(settings: &Settings, launcher: &dyn Launcher) -> (Vec<Startup>, Option<ServiceInfo>) {
        let seen = Rc::new(RefCell::new(Vec::new()));
        let sink = seen.clone();
        let info = run(settings, launcher, &mut |_| {}, &mut |s| {
            sink.borrow_mut().push(s)
        });
        let steps = seen.borrow().clone();
        (steps, info)
    }

    #[test]
    fn the_service_is_stored_before_running_is_published() {
        let dir = tempfile::tempdir().expect("tempdir");
        let service = FakeService::start("1.7.0");
        fs::write(dir.path().join(state::FILE), service.json()).expect("write");
        let order = Rc::new(RefCell::new(Vec::new()));
        let (stored, published) = (order.clone(), order.clone());
        run(
            &settings(dir.path()),
            &Never,
            &mut |_| stored.borrow_mut().push("stored"),
            &mut |s| {
                if matches!(s, Startup::Running { .. }) {
                    published.borrow_mut().push("running");
                }
            },
        );
        assert_eq!(*order.borrow(), vec!["stored", "running"]);
    }

    struct Never;

    impl Launcher for Never {
        fn describe(&self) -> String {
            "never".into()
        }

        fn launch(&self) -> io::Result<Box<dyn Launched>> {
            panic!("must not launch");
        }
    }

    struct Missing;

    impl Launcher for Missing {
        fn describe(&self) -> String {
            "no-such-adperf-engine serve".into()
        }

        fn launch(&self) -> io::Result<Box<dyn Launched>> {
            Err(io::Error::new(io::ErrorKind::NotFound, "program not found"))
        }
    }

    struct Dies {
        code: i32,
        line: &'static str,
    }

    struct Gone {
        code: i32,
        line: &'static str,
    }

    impl Launched for Gone {
        fn exit_code(&mut self) -> Option<Option<i32>> {
            Some(Some(self.code))
        }

        fn stop(&mut self) {}

        fn error_line(&self) -> String {
            self.line.to_string()
        }
    }

    impl Launcher for Dies {
        fn describe(&self) -> String {
            "dies".into()
        }

        fn launch(&self) -> io::Result<Box<dyn Launched>> {
            Ok(Box::new(Gone {
                code: self.code,
                line: self.line,
            }))
        }
    }

    struct Brings {
        dir: PathBuf,
        file: String,
        delay: Duration,
    }

    struct Alive;

    impl Launched for Alive {
        fn exit_code(&mut self) -> Option<Option<i32>> {
            None
        }

        fn stop(&mut self) {}

        fn error_line(&self) -> String {
            String::new()
        }
    }

    impl Launcher for Brings {
        fn describe(&self) -> String {
            "brings".into()
        }

        fn launch(&self) -> io::Result<Box<dyn Launched>> {
            let (dir, file, delay) = (self.dir.clone(), self.file.clone(), self.delay);
            thread::spawn(move || {
                thread::sleep(delay);
                fs::write(dir.join(state::FILE), file).expect("write service.json");
            });
            Ok(Box::new(Alive))
        }
    }

    struct Silent;

    impl Launcher for Silent {
        fn describe(&self) -> String {
            "silent".into()
        }

        fn launch(&self) -> io::Result<Box<dyn Launched>> {
            Ok(Box::new(Alive))
        }
    }

    #[test]
    fn a_live_service_goes_straight_to_running_without_launching() {
        let dir = tempfile::tempdir().expect("tempdir");
        let service = FakeService::start("1.7.0");
        fs::write(dir.path().join(state::FILE), service.json()).expect("write");
        let (steps, info) = record(&settings(dir.path()), &Never);
        assert_eq!(
            steps,
            vec![
                Startup::Starting {
                    step: Step::Looking
                },
                Startup::Running {
                    engine: "9.9.9".into(),
                    contract: "1.7.0".into()
                }
            ]
        );
        assert_eq!(info.expect("connected").port, service.info.port);
    }

    #[test]
    fn a_missing_file_launches_then_opens_then_runs() {
        let dir = tempfile::tempdir().expect("tempdir");
        let service = FakeService::start("1.8.2");
        let launcher = Brings {
            dir: dir.path().to_path_buf(),
            file: service.json(),
            delay: Duration::from_millis(80),
        };
        let (steps, info) = record(&settings(dir.path()), &launcher);
        assert_eq!(
            steps[0],
            Startup::Starting {
                step: Step::Looking
            }
        );
        assert_eq!(
            steps[1],
            Startup::Starting {
                step: Step::Launching
            }
        );
        assert!(
            matches!(steps.last(), Some(Startup::Running { contract, .. }) if contract == "1.8.2")
        );
        assert!(info.is_some());
    }

    #[test]
    fn a_stale_file_is_replaced_by_a_launch() {
        let dir = tempfile::tempdir().expect("tempdir");
        let port = {
            let l = std::net::TcpListener::bind("127.0.0.1:0").expect("bind");
            l.local_addr().expect("addr").port()
        };
        let stale = format!(
            r#"{{"pid":1,"port":{port},"token":"x","service_id":"old","engine":"0","contract":"1.0.0"}}"#
        );
        fs::write(dir.path().join(state::FILE), stale).expect("write");
        let fresh = FakeService::start("1.7.0");
        let launcher = Brings {
            dir: dir.path().to_path_buf(),
            file: fresh.json(),
            delay: Duration::from_millis(50),
        };
        let (steps, info) = record(&settings(dir.path()), &launcher);
        assert!(steps.contains(&Startup::Starting {
            step: Step::Launching
        }));
        assert_eq!(info.expect("connected").service_id, "svc-1");
    }

    #[test]
    fn a_missing_program_fails_with_engine_missing() {
        let dir = tempfile::tempdir().expect("tempdir");
        let (steps, info) = record(&settings(dir.path()), &Missing);
        assert!(info.is_none());
        assert_eq!(
            steps.last(),
            Some(&Startup::Failed {
                failure: Failure::EngineMissing {
                    command: "no-such-adperf-engine serve".into(),
                    reason: "program not found".into()
                }
            })
        );
    }

    #[test]
    fn a_second_service_on_the_ledger_is_data_in_use() {
        let dir = tempfile::tempdir().expect("tempdir");
        let launcher = Dies {
            code: 1,
            line: "error: the ledger C:\\d\\ledger.duckdb is in use by service pid 4242 on port 51234",
        };
        let (steps, _) = record(&settings(dir.path()), &launcher);
        match steps.last() {
            Some(Startup::Failed {
                failure: Failure::DataInUse { pid, port, line },
            }) => {
                assert_eq!((*pid, *port), (Some(4242), Some(51234)));
                assert!(line.starts_with("error:"));
            }
            other => panic!("{other:?}"),
        }
    }

    #[test]
    fn the_ledger_held_by_another_process_has_no_pid() {
        assert_eq!(
            parse_in_use("error: the ledger x is in use by another process"),
            Some((None, None))
        );
        assert_eq!(parse_in_use("error: disk full"), None);
    }

    #[test]
    fn any_other_early_exit_is_engine_exited_with_the_code() {
        let dir = tempfile::tempdir().expect("tempdir");
        let launcher = Dies {
            code: 3,
            line: "error: state directory is not writable",
        };
        let (steps, _) = record(&settings(dir.path()), &launcher);
        assert_eq!(
            steps.last(),
            Some(&Startup::Failed {
                failure: Failure::EngineExited {
                    code: Some(3),
                    line: "error: state directory is not writable".into()
                }
            })
        );
    }

    #[test]
    fn an_engine_that_never_writes_service_json_times_out() {
        let dir = tempfile::tempdir().expect("tempdir");
        let mut quick = settings(dir.path());
        quick.timeout = Duration::from_millis(150);
        let (steps, info) = record(&quick, &Silent);
        assert!(info.is_none());
        assert!(matches!(
            steps.last(),
            Some(Startup::Failed {
                failure: Failure::TimedOut { .. }
            })
        ));
    }

    #[test]
    fn a_newer_major_contract_is_a_mismatch_and_not_running() {
        let dir = tempfile::tempdir().expect("tempdir");
        let service = FakeService::start("2.0.0");
        fs::write(dir.path().join(state::FILE), service.json()).expect("write");
        let (steps, info) = record(&settings(dir.path()), &Never);
        assert!(info.is_none());
        assert_eq!(
            steps.last(),
            Some(&Startup::Failed {
                failure: Failure::ContractMismatch {
                    engine_contract: "2.0.0".into(),
                    supported_major: 1
                }
            })
        );
    }

    #[test]
    fn the_last_error_line_is_read_from_the_log() {
        let dir = tempfile::tempdir().expect("tempdir");
        let log = dir.path().join("serve.log");
        fs::write(
            &log,
            "serving...\nerror: first\n\nerror: second\ntrailing noise\n",
        )
        .expect("write");
        assert_eq!(last_error_line(&log), "error: second");
        fs::write(&log, "only noise\n").expect("write");
        assert_eq!(last_error_line(&log), "only noise");
        assert_eq!(last_error_line(&dir.path().join("none.log")), "");
    }

    fn executable(dir: &Path, name: &str) -> PathBuf {
        fs::create_dir_all(dir).expect("mkdir");
        let file = dir.join(format!("{name}{}", std::env::consts::EXE_SUFFIX));
        fs::write(&file, "").expect("write");
        file
    }

    #[test]
    fn engine_program_is_found_in_a_fixed_order() {
        let dir = tempfile::tempdir().expect("tempdir");
        let nested = dir.path().join("app").join("crates").join("adperf-tui");
        fs::create_dir_all(&nested).expect("mkdir");
        let scripts = if cfg!(windows) { "Scripts" } else { "bin" };
        let venv = executable(&dir.path().join(".venv").join(scripts), ENGINE_NAME);
        let beside = executable(&dir.path().join("installed"), ENGINE_NAME);
        let none = state::Vars::default();
        let installed = dir.path().join("installed");

        let set = state::Vars::of([("ADPERF_SERVE_CMD", "/opt/engine")]);
        assert_eq!(
            find_engine(&set, Some(&installed), &nested),
            PathBuf::from("/opt/engine")
        );
        assert_eq!(find_engine(&none, Some(&installed), &nested), beside);
        assert_eq!(find_engine(&none, None, &nested), venv);
        let empty = dir.path().join("empty");
        fs::create_dir_all(&empty).expect("mkdir");
        assert_eq!(find_engine(&none, Some(&empty), &nested), venv);
        let elsewhere = tempfile::tempdir().expect("tempdir");
        assert_eq!(
            find_engine(&none, Some(&empty), elsewhere.path()),
            PathBuf::from(ENGINE_NAME)
        );
    }
}
