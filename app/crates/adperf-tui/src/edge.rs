use std::cell::Cell;
use std::env;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::mpsc::{self, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

use adperf_client::route::{Day, Decision, Route, Segment, Verdict};
use adperf_client::service::{self, CallError, Reply};
use adperf_client::startup::{self, ServeProcess, Settings, Startup};
use adperf_client::state::{self, Locations, Platform, ServiceInfo, Vars};
use adperf_client::upload::{self, Overrides, Uploads};
use crossterm::event::{self, DisableMouseCapture, EnableMouseCapture, Event, KeyEventKind};
use crossterm::execute;

use crate::front::Launch;
use crate::model::{Answer, Effect, Load, Model, Msg, Screen, ServiceState};
use crate::motion::{self, TICK};
use crate::reading;
use crate::sheet::{Decided, Purpose};
use crate::theme::Theme;
use crate::update::update;
use crate::upload::UploadMsg;
use crate::view::view;

const START_TIMEOUT: Duration = Duration::from_secs(45);
const CALL_TIMEOUT: Duration = Duration::from_secs(30);

struct Shared {
    info: Mutex<Option<ServiceInfo>>,
    uploads: Mutex<Uploads>,
    locations: Locations,
    vars: Vars,
    as_of: Option<Day>,
}

pub fn wants_ascii<'a>(get: impl Fn(&str) -> Option<&'a str>) -> bool {
    let utf8 = |value: &str| {
        let upper = value.to_ascii_uppercase();
        upper.contains("UTF-8") || upper.contains("UTF8")
    };
    get("ADPERF_ASCII") == Some("1")
        || get("TERM") == Some("linux")
        || get("LANG").is_some_and(|lang| !lang.is_empty() && !utf8(lang))
}

fn segment(key: Option<&str>) -> Result<Segment, String> {
    Segment::try_from(key.ok_or("no campaign is open")?.to_owned())
}

pub fn target(screen: Screen, key: Option<&str>, as_of: Option<&Day>) -> Result<String, String> {
    let route = match screen {
        Screen::Overview => Route::Home {
            as_of: as_of.cloned(),
            limit: None,
            offset: None,
        },
        Screen::Brief => Route::Recommendations {
            as_of: as_of.cloned(),
            limit: None,
        },
        Screen::Changes => Route::Changes {
            as_of: as_of.cloned(),
            since: None,
        },
        Screen::Record => Route::TrackRecord {
            as_of: as_of.cloned(),
        },
        Screen::Data => Route::Readiness {
            as_of: as_of.cloned(),
        },
        Screen::Campaign => Route::Campaign {
            id: segment(key)?,
            as_of: as_of.cloned(),
        },
        Screen::Segments => Route::Segments {
            campaign: segment(key)?,
            as_of: as_of.cloned(),
        },
    };
    Ok(route.target())
}

fn call(shared: &Shared, target: &str, body: Option<&str>) -> Result<Reply, CallError> {
    let info = shared
        .info
        .lock()
        .expect("info lock")
        .clone()
        .ok_or(CallError::NotRunning)?;
    let reply = service::send(&info, target, body, CALL_TIMEOUT)?;
    if reply.status != 401 {
        return Ok(reply);
    }
    match state::read_info(&shared.locations.state_dir) {
        Some(fresh) if fresh != info => {
            *shared.info.lock().expect("info lock") = Some(fresh.clone());
            service::send(&fresh, target, body, CALL_TIMEOUT)
        }
        _ => Ok(reply),
    }
}

fn read<T>(sent: Result<Result<Reply, CallError>, String>, parse: fn(Reply) -> Load<T>) -> Load<T> {
    match sent {
        Err(message) => Load::Broken(message),
        Ok(Ok(reply)) => parse(reply),
        Ok(Err(error)) => reading::failed_call(error),
    }
}

fn answer(shared: &Shared, screen: Screen, key: Option<String>) -> Answer {
    let sent =
        target(screen, key.as_deref(), shared.as_of.as_ref()).map(|path| call(shared, &path, None));
    let held = key.unwrap_or_default();
    match screen {
        Screen::Overview => Answer::Overview(read(sent, reading::home)),
        Screen::Brief => Answer::Brief(read(sent, reading::brief)),
        Screen::Changes => Answer::Changes(read(sent, reading::changes)),
        Screen::Record => Answer::Record(read(sent, reading::record)),
        Screen::Data => Answer::Data(read(sent, reading::data)),
        Screen::Campaign => Answer::Campaign {
            key: held,
            load: read(sent, reading::campaign),
        },
        Screen::Segments => Answer::Segments {
            key: held,
            load: read(sent, reading::segments),
        },
    }
}

fn spawn_fetch(
    shared: &Arc<Shared>,
    tx: &Sender<Msg>,
    screen: Screen,
    key: Option<String>,
    after: Option<Duration>,
) {
    let (shared, tx) = (shared.clone(), tx.clone());
    thread::spawn(move || {
        if let Some(delay) = after {
            thread::sleep(delay);
        }
        let _ = tx.send(Msg::Answer(Box::new(answer(&shared, screen, key))));
        if screen == Screen::Data {
            let sent = call(&shared, &Route::Uploads.target(), None);
            let load = read(Ok(sent), reading::uploads);
            let _ = tx.send(Msg::Answer(Box::new(Answer::Uploads(load))));
        }
    });
}

fn spawn_startup(shared: &Arc<Shared>, tx: &Sender<Msg>) {
    let (shared, tx) = (shared.clone(), tx.clone());
    thread::spawn(move || {
        let settings = Settings {
            state_dir: shared.locations.state_dir.clone(),
            timeout: START_TIMEOUT,
            interval: Duration::from_millis(150),
            probe_timeout: Duration::from_secs(2),
        };
        let launcher = ServeProcess {
            program: startup::engine_program(&shared.vars, Path::new(env!("CARGO_MANIFEST_DIR"))),
            ledger: shared.locations.ledger.clone(),
            service_dir: shared.vars.get("ADPERF_SERVICE_DIR").map(PathBuf::from),
            origins: Vec::new(),
            log: env::temp_dir().join("adperf-tui-serve.log"),
        };
        let port = Cell::new(0u16);
        let info = startup::run(
            &settings,
            &launcher,
            &mut |info| {
                port.set(info.port);
                *shared.info.lock().expect("info lock") = Some(info.clone());
            },
            &mut |next| {
                let state = match next {
                    Startup::Starting { step } => ServiceState::Starting(step),
                    Startup::Running { .. } => ServiceState::Running { port: port.get() },
                    Startup::Failed { failure } => ServiceState::Failed(failure),
                };
                let _ = tx.send(Msg::Service(state));
            },
        );
        if info.is_none() {
            *shared.info.lock().expect("info lock") = None;
        }
    });
}

fn broken<T>(sent: Result<Reply, CallError>, parse: fn(Reply) -> T, fail: fn(String) -> T) -> T {
    match sent {
        Ok(reply) => parse(reply),
        Err(error) => match reading::failed_call::<()>(error) {
            Load::Broken(message) => fail(message),
            _ => fail("the call failed".to_owned()),
        },
    }
}

fn spawn_choose(shared: &Arc<Shared>, tx: &Sender<Msg>, path: String) {
    let (shared, tx) = (shared.clone(), tx.clone());
    thread::spawn(move || {
        let result = upload::validate(Path::new(&path))
            .map(|file| shared.uploads.lock().expect("uploads lock").hold(file));
        let _ = tx.send(Msg::Upload(Box::new(UploadMsg::Chosen { path, result })));
    });
}

fn spawn_preview(
    shared: &Arc<Shared>,
    tx: &Sender<Msg>,
    handle: upload::HandleId,
    platform: upload::UploadPlatform,
) {
    let issued = shared.uploads.lock().expect("uploads lock").preview_body(
        &handle,
        &Overrides::default(),
        platform,
    );
    let Ok(request) = issued else {
        let _ = tx.send(Msg::Upload(Box::new(UploadMsg::Lost(handle))));
        return;
    };
    let generation = request.generation;
    let _ = tx.send(Msg::Upload(Box::new(UploadMsg::Issued {
        handle: handle.clone(),
        generation,
    })));
    let (shared, tx) = (shared.clone(), tx.clone());
    thread::spawn(move || {
        let sent = call(&shared, upload::PREVIEW_TARGET, Some(&request.body));
        let load = read(Ok(sent), reading::upload_preview);
        if let Load::Ready(envelope) = &load {
            shared.uploads.lock().expect("uploads lock").previewed(
                &handle,
                generation,
                envelope.data.upload_id.clone(),
            );
        }
        let _ = tx.send(Msg::Upload(Box::new(UploadMsg::Previewed {
            handle,
            generation,
            load: Box::new(load),
        })));
    });
}

fn spawn_commit(shared: &Arc<Shared>, tx: &Sender<Msg>, handle: &upload::HandleId) {
    let body = shared
        .uploads
        .lock()
        .expect("uploads lock")
        .commit_body(handle);
    let Ok(body) = body else {
        let _ = tx.send(Msg::Job {
            purpose: Purpose::Commit,
            load: Box::new(Load::Broken(
                "Preview the file again before uploading.".to_owned(),
            )),
        });
        return;
    };
    let (shared, tx) = (shared.clone(), tx.clone());
    thread::spawn(move || {
        let sent = call(&shared, upload::COMMIT_TARGET, Some(&body));
        let load = read(Ok(sent), reading::job);
        let _ = tx.send(Msg::Job {
            purpose: Purpose::Commit,
            load: Box::new(load),
        });
    });
}

fn spawn_decide(shared: &Arc<Shared>, tx: &Sender<Msg>, id: String, verdict: Verdict) {
    let word = match verdict {
        Verdict::Approved => "approved",
        Verdict::Rejected => "rejected",
        Verdict::Pending => "pending",
    };
    let decision =
        serde_json::from_value::<Decision>(serde_json::json!({"id": id, "verdict": word}));
    let (shared, tx) = (shared.clone(), tx.clone());
    thread::spawn(move || {
        let decided = match decision {
            Err(error) => Decided::Broken(error.to_string()),
            Ok(decision) => broken(
                call(&shared, Decision::TARGET, Some(&decision.body())),
                reading::decision,
                Decided::Broken,
            ),
        };
        let _ = tx.send(Msg::Decided(Box::new(decided)));
    });
}

fn spawn_poll(
    shared: &Arc<Shared>,
    tx: &Sender<Msg>,
    id: String,
    purpose: Purpose,
    after: Duration,
) {
    let (shared, tx) = (shared.clone(), tx.clone());
    thread::spawn(move || {
        thread::sleep(after);
        let load = match Segment::try_from(id) {
            Err(message) => Load::Broken(message),
            Ok(id) => read(
                Ok(call(&shared, &Route::Job { id }.target(), None)),
                reading::job,
            ),
        };
        let _ = tx.send(Msg::Job {
            purpose,
            load: Box::new(load),
        });
    });
}

fn run_effects(effects: Vec<Effect>, shared: &Arc<Shared>, tx: &Sender<Msg>) {
    for effect in effects {
        match effect {
            Effect::Fetch { screen, key, after } => spawn_fetch(shared, tx, screen, key, after),
            Effect::StartService => spawn_startup(shared, tx),
            Effect::Choose { path } => spawn_choose(shared, tx, path),
            Effect::Preview { handle, platform } => spawn_preview(shared, tx, handle, platform),
            Effect::Commit { handle } => spawn_commit(shared, tx, &handle),
            Effect::Release { handle } => shared
                .uploads
                .lock()
                .expect("uploads lock")
                .release(&handle),
            Effect::Decide { id, verdict } => spawn_decide(shared, tx, id, verdict),
            Effect::PollJob { id, purpose, after } => spawn_poll(shared, tx, id, purpose, after),
        }
    }
}

const IDLE: Duration = Duration::from_millis(200);
const MAX_CATCH_UP: u128 = 8;

fn read_event(inbox: &mut Vec<Msg>) -> io::Result<()> {
    match event::read()? {
        Event::Key(key) if key.kind == KeyEventKind::Press => inbox.push(Msg::Key(key)),
        Event::Mouse(mouse) => inbox.push(Msg::Mouse(mouse)),
        Event::Resize(width, height) => inbox.push(Msg::Resize(width, height)),
        _ => {}
    }
    Ok(())
}

fn event_loop(
    terminal: &mut ratatui::DefaultTerminal,
    shared: &Arc<Shared>,
    tx: &Sender<Msg>,
    rx: &Receiver<Msg>,
    mut model: Model,
) -> io::Result<()> {
    let ascii = model.ascii;
    let size = terminal.size()?;
    model.size = (size.width, size.height);
    spawn_startup(shared, tx);
    let mut dirty = true;
    let mut last_tick = Instant::now();
    loop {
        if dirty {
            terminal.draw(|frame| view(&model, frame))?;
            dirty = false;
        }
        if model.quit {
            return Ok(());
        }
        let wait = model
            .cadence()
            .map_or(IDLE, |cadence| cadence.saturating_sub(last_tick.elapsed()));
        let mut inbox = Vec::new();
        if event::poll(wait)? {
            read_event(&mut inbox)?;
            while event::poll(Duration::ZERO)? {
                read_event(&mut inbox)?;
            }
        }
        inbox.extend(rx.try_iter());
        match model.cadence() {
            Some(cadence) if last_tick.elapsed() >= cadence => {
                let steps =
                    (last_tick.elapsed().as_millis() / TICK.as_millis()).clamp(1, MAX_CATCH_UP);
                inbox.extend((0..steps).map(|_| Msg::Tick));
                last_tick = Instant::now();
            }
            Some(_) => {}
            None => last_tick = Instant::now(),
        }
        dirty |= !inbox.is_empty();
        let cadence_before = model.cadence();
        for msg in inbox {
            let (next, effects) = update(std::mem::replace(&mut model, Model::new(ascii)), msg);
            model = next;
            run_effects(effects, shared, tx);
        }
        if model.cadence() != cadence_before {
            last_tick = Instant::now();
        }
    }
}

pub fn mouse_off_on_panic(off: impl Fn() + Send + Sync + 'static) {
    let previous = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        off();
        previous(info);
    }));
}

pub fn run(launch: Launch) -> io::Result<()> {
    let Launch {
        as_of,
        landing,
        data_dir,
    } = launch;
    let mut vars = Vars::from_process();
    if let Some(dir) = &data_dir {
        vars = vars.with_data_dir(dir);
    }
    let cwd = env::current_dir()?;
    let locations = state::locate(Platform::host(), &vars, &cwd);
    let ascii = wants_ascii(|key| vars.get(key));
    let theme = Theme::pick(|key| vars.get(key));
    let motion_on = motion::wanted(|key| vars.get(key));
    let mut model = Model::new(ascii);
    model.theme = theme;
    model.motion.on = motion_on;
    if let Some(landing) = landing {
        model.land(landing);
    }
    let shared = Arc::new(Shared {
        info: Mutex::new(None),
        uploads: Mutex::new(Uploads::default()),
        locations,
        vars,
        as_of,
    });
    let (tx, rx) = mpsc::channel();
    let mut terminal = ratatui::init();
    let _ = execute!(io::stdout(), EnableMouseCapture);
    mouse_off_on_panic(|| {
        let _ = execute!(io::stdout(), DisableMouseCapture);
    });
    let result = event_loop(&mut terminal, &shared, &tx, &rx, model);
    let _ = execute!(io::stdout(), DisableMouseCapture);
    ratatui::restore();
    result
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ascii_with(pairs: &'static [(&str, &str)]) -> bool {
        wants_ascii(|key| pairs.iter().find(|(k, _)| *k == key).map(|(_, v)| *v))
    }

    #[test]
    fn ascii_is_chosen_by_the_switch_the_linux_console_or_a_non_utf8_locale() {
        assert!(ascii_with(&[("ADPERF_ASCII", "1")]));
        assert!(ascii_with(&[("TERM", "linux")]));
        assert!(ascii_with(&[("LANG", "C")]));
        assert!(!ascii_with(&[("LANG", "en_US.UTF-8")]));
        assert!(!ascii_with(&[("TERM", "xterm-256color")]));
        assert!(!ascii_with(&[]));
    }

    #[test]
    fn a_chosen_day_rides_on_every_screen_that_takes_one() {
        let day = Day::try_from("2026-03-02".to_owned()).expect("day");
        let day = Some(&day);
        assert_eq!(
            target(Screen::Overview, None, day).as_deref(),
            Ok("/home?as_of=2026-03-02")
        );
        assert_eq!(
            target(Screen::Campaign, Some("c1"), day).as_deref(),
            Ok("/campaigns/c1?as_of=2026-03-02")
        );
    }

    #[test]
    fn each_screen_reads_its_own_route() {
        assert_eq!(target(Screen::Overview, None, None).as_deref(), Ok("/home"));
        assert_eq!(
            target(Screen::Brief, None, None).as_deref(),
            Ok("/recommendations")
        );
        assert_eq!(
            target(Screen::Changes, None, None).as_deref(),
            Ok("/changes")
        );
        assert_eq!(
            target(Screen::Record, None, None).as_deref(),
            Ok("/track-record")
        );
        assert_eq!(
            target(Screen::Data, None, None).as_deref(),
            Ok("/readiness")
        );
        assert_eq!(
            target(Screen::Campaign, Some("c1"), None).as_deref(),
            Ok("/campaigns/c1")
        );
        assert_eq!(
            target(Screen::Segments, Some("c1"), None).as_deref(),
            Ok("/segments/c1")
        );
    }

    #[test]
    fn a_campaign_route_needs_an_open_campaign_with_a_key_a_path_can_hold() {
        assert!(target(Screen::Campaign, None, None).is_err());
        assert!(target(Screen::Segments, Some("a/b"), None).is_err());
    }

    mod served {
        use std::fs;
        use std::io::{Read, Write};
        use std::net::TcpListener;

        use adperf_client::upload::HandleId;

        use super::*;

        type Seen = Arc<Mutex<Vec<(String, String)>>>;

        fn fixture(name: &str) -> String {
            let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                .join("../../fixtures")
                .join(format!("{name}.json"));
            fs::read_to_string(path).expect("fixture")
        }

        fn serve(routes: Vec<(&'static str, u16, String)>) -> (ServiceInfo, Seen) {
            let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
            let port = listener.local_addr().expect("addr").port();
            let seen: Seen = Arc::new(Mutex::new(Vec::new()));
            let seen_in = seen.clone();
            thread::spawn(move || {
                for stream in listener.incoming() {
                    let Ok(mut stream) = stream else { continue };
                    let mut raw = Vec::new();
                    let mut chunk = [0u8; 4096];
                    loop {
                        let n = stream.read(&mut chunk).unwrap_or(0);
                        raw.extend_from_slice(&chunk[..n]);
                        let text = String::from_utf8_lossy(&raw).to_string();
                        let Some((head, body)) = text.split_once("\r\n\r\n") else {
                            if n == 0 {
                                break;
                            }
                            continue;
                        };
                        let wanted = head
                            .to_lowercase()
                            .lines()
                            .find_map(|l| l.strip_prefix("content-length: ").map(str::to_owned))
                            .and_then(|v| v.trim().parse::<usize>().ok())
                            .unwrap_or(0);
                        if body.len() >= wanted || n == 0 {
                            break;
                        }
                    }
                    let text = String::from_utf8_lossy(&raw).to_string();
                    let line = text.lines().next().unwrap_or("").to_owned();
                    let body = text
                        .split_once("\r\n\r\n")
                        .map_or("", |(_, b)| b)
                        .to_owned();
                    seen_in.lock().expect("lock").push((line.clone(), body));
                    let (status, payload) = routes
                        .iter()
                        .find(|(prefix, _, _)| line.starts_with(prefix))
                        .map_or((404, "{}".to_owned()), |(_, s, b)| (*s, b.clone()));
                    let reply = format!(
                        "HTTP/1.1 {status} X\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{payload}",
                        payload.len()
                    );
                    let _ = stream.write_all(reply.as_bytes());
                }
            });
            let info = ServiceInfo {
                pid: std::process::id(),
                port,
                token: "t0ken".into(),
                service_id: "svc-1".into(),
                engine: "9.9.9".into(),
                contract: "1.8.0".into(),
            };
            (info, seen)
        }

        fn shared(info: ServiceInfo) -> Arc<Shared> {
            let vars = Vars::from_process();
            let cwd = env::current_dir().expect("cwd");
            Arc::new(Shared {
                info: Mutex::new(Some(info)),
                uploads: Mutex::new(Uploads::default()),
                locations: state::locate(Platform::host(), &vars, &cwd),
                vars,
                as_of: None,
            })
        }

        fn next(rx: &Receiver<Msg>) -> Msg {
            rx.recv_timeout(Duration::from_secs(10)).expect("a message")
        }

        fn handle_of(msg: &Msg) -> HandleId {
            match msg {
                Msg::Upload(inner) => match &**inner {
                    UploadMsg::Chosen {
                        result: Ok(chosen), ..
                    } => chosen.handle.clone(),
                    other => panic!("not chosen: {other:?}"),
                },
                other => panic!("not an upload message: {other:?}"),
            }
        }

        #[test]
        fn an_upload_runs_choose_preview_and_commit_with_the_bodies_the_service_takes() {
            let export = fs::canonicalize(
                PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                    .join("../../fixtures/exports/meta-clean.csv"),
            )
            .expect("export");
            let (info, seen) = serve(vec![
                (
                    "POST /uploads/preview",
                    200,
                    fixture("upload_preview_clean"),
                ),
                ("POST /uploads/commit", 202, fixture("upload_commit_queued")),
                ("GET /jobs/j1", 200, fixture("upload_commit_done")),
            ]);
            let shared = shared(info);
            let (tx, rx) = mpsc::channel();
            run_effects(
                vec![Effect::Choose {
                    path: export.to_string_lossy().into_owned(),
                }],
                &shared,
                &tx,
            );
            let chosen = next(&rx);
            let handle = handle_of(&chosen);
            run_effects(
                vec![Effect::Preview {
                    handle: handle.clone(),
                    platform: upload::UploadPlatform::Auto,
                }],
                &shared,
                &tx,
            );
            let Msg::Upload(issued) = next(&rx) else {
                panic!("issued first");
            };
            let UploadMsg::Issued { generation, .. } = *issued else {
                panic!("issued first");
            };
            let Msg::Upload(previewed) = next(&rx) else {
                panic!("previewed");
            };
            let UploadMsg::Previewed {
                generation: back,
                load,
                ..
            } = *previewed
            else {
                panic!("previewed");
            };
            assert_eq!(back, generation);
            assert!(matches!(*load, Load::Ready(_)));
            run_effects(
                vec![Effect::Commit {
                    handle: handle.clone(),
                }],
                &shared,
                &tx,
            );
            let Msg::Job { purpose, load } = next(&rx) else {
                panic!("a job");
            };
            assert_eq!(purpose, Purpose::Commit);
            assert!(matches!(*load, Load::Computing(_)));
            run_effects(
                vec![Effect::PollJob {
                    id: "j1".to_owned(),
                    purpose: Purpose::Commit,
                    after: Duration::ZERO,
                }],
                &shared,
                &tx,
            );
            let Msg::Job { load, .. } = next(&rx) else {
                panic!("a job");
            };
            assert!(matches!(*load, Load::Ready(_)));
            let seen = seen.lock().expect("lock");
            let preview: serde_json::Value = serde_json::from_str(&seen[0].1).expect("json");
            assert_eq!(preview["platform"], "auto");
            assert_eq!(
                preview["path"].as_str().map(PathBuf::from),
                Some(export.clone())
            );
            let commit: serde_json::Value = serde_json::from_str(&seen[1].1).expect("json");
            assert_eq!(commit["upload_id"], "a26ca29558adae79");
            assert!(seen[2].0.starts_with("GET /jobs/j1"));
        }

        #[test]
        fn a_commit_before_any_preview_is_refused_on_the_client_and_asks_the_service_nothing() {
            let (info, seen) = serve(Vec::new());
            let shared = shared(info);
            let (tx, rx) = mpsc::channel();
            let export = fs::canonicalize(
                PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                    .join("../../fixtures/exports/meta-clean.csv"),
            )
            .expect("export");
            run_effects(
                vec![Effect::Choose {
                    path: export.to_string_lossy().into_owned(),
                }],
                &shared,
                &tx,
            );
            let handle = handle_of(&next(&rx));
            run_effects(vec![Effect::Commit { handle }], &shared, &tx);
            let Msg::Job { load, .. } = next(&rx) else {
                panic!("a job");
            };
            assert!(matches!(*load, Load::Broken(_)));
            assert!(seen.lock().expect("lock").is_empty());
        }

        #[test]
        fn a_path_that_is_not_there_is_refused_before_anything_is_sent() {
            let (info, seen) = serve(Vec::new());
            let shared = shared(info);
            let (tx, rx) = mpsc::channel();
            run_effects(
                vec![Effect::Choose {
                    path: "notes.txt".to_owned(),
                }],
                &shared,
                &tx,
            );
            let Msg::Upload(msg) = next(&rx) else {
                panic!("a message");
            };
            assert!(matches!(
                *msg,
                UploadMsg::Chosen {
                    result: Err(upload::Rejection::Missing),
                    ..
                }
            ));
            assert!(seen.lock().expect("lock").is_empty());
        }

        #[test]
        fn a_decision_posts_the_id_and_verdict_and_reads_the_recorded_answer() {
            let (info, seen) = serve(vec![("POST /decision", 200, fixture("decision_approved"))]);
            let shared = shared(info);
            let (tx, rx) = mpsc::channel();
            run_effects(
                vec![Effect::Decide {
                    id: "r-ffda9ac459".to_owned(),
                    verdict: Verdict::Approved,
                }],
                &shared,
                &tx,
            );
            let Msg::Decided(decided) = next(&rx) else {
                panic!("decided");
            };
            assert!(matches!(*decided, Decided::Recorded(_)));
            let seen = seen.lock().expect("lock");
            let body: serde_json::Value = serde_json::from_str(&seen[0].1).expect("json");
            assert_eq!(
                body,
                serde_json::json!({"id": "r-ffda9ac459", "verdict": "approved"})
            );
        }

        #[test]
        fn a_decision_id_the_route_would_refuse_never_leaves_the_client() {
            let (info, seen) = serve(Vec::new());
            let shared = shared(info);
            let (tx, rx) = mpsc::channel();
            run_effects(
                vec![Effect::Decide {
                    id: "../x".to_owned(),
                    verdict: Verdict::Rejected,
                }],
                &shared,
                &tx,
            );
            let Msg::Decided(decided) = next(&rx) else {
                panic!("decided");
            };
            assert!(matches!(*decided, Decided::Broken(_)));
            assert!(seen.lock().expect("lock").is_empty());
        }
    }
}
