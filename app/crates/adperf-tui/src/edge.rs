use std::cell::Cell;
use std::env;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::mpsc::{self, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

use adperf_client::route::{Route, Segment};
use adperf_client::service::{self, CallError, Reply};
use adperf_client::startup::{self, ServeProcess, Settings, Startup};
use adperf_client::state::{self, Locations, Platform, ServiceInfo, Vars};
use crossterm::event::{self, DisableMouseCapture, EnableMouseCapture, Event, KeyEventKind};
use crossterm::execute;

use crate::model::{Answer, Effect, Load, Model, Msg, Screen, ServiceState};
use crate::motion::{self, TICK};
use crate::reading;
use crate::theme::Theme;
use crate::update::update;
use crate::view::view;

const START_TIMEOUT: Duration = Duration::from_secs(45);
const CALL_TIMEOUT: Duration = Duration::from_secs(30);

struct Shared {
    info: Mutex<Option<ServiceInfo>>,
    locations: Locations,
    vars: Vars,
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

pub fn target(screen: Screen, key: Option<&str>) -> Result<String, String> {
    let route = match screen {
        Screen::Overview => Route::Home {
            as_of: None,
            limit: None,
            offset: None,
        },
        Screen::Brief => Route::Recommendations {
            as_of: None,
            limit: None,
        },
        Screen::Changes => Route::Changes {
            as_of: None,
            since: None,
        },
        Screen::Record => Route::TrackRecord { as_of: None },
        Screen::Data => Route::Readiness { as_of: None },
        Screen::Campaign => Route::Campaign {
            id: segment(key)?,
            as_of: None,
        },
        Screen::Segments => Route::Segments {
            campaign: segment(key)?,
            as_of: None,
        },
    };
    Ok(route.target())
}

fn call(shared: &Shared, target: &str) -> Result<Reply, CallError> {
    let info = shared
        .info
        .lock()
        .expect("info lock")
        .clone()
        .ok_or(CallError::NotRunning)?;
    let reply = service::send(&info, target, None, CALL_TIMEOUT)?;
    if reply.status != 401 {
        return Ok(reply);
    }
    match state::read_info(&shared.locations.state_dir) {
        Some(fresh) if fresh != info => {
            *shared.info.lock().expect("info lock") = Some(fresh.clone());
            service::send(&fresh, target, None, CALL_TIMEOUT)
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
    let sent = target(screen, key.as_deref()).map(|path| call(shared, &path));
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
            program: startup::default_serve_program(
                &shared.vars,
                Path::new(env!("CARGO_MANIFEST_DIR")),
            ),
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

fn run_effects(effects: Vec<Effect>, shared: &Arc<Shared>, tx: &Sender<Msg>) {
    for effect in effects {
        match effect {
            Effect::Fetch { screen, key, after } => spawn_fetch(shared, tx, screen, key, after),
            Effect::StartService => spawn_startup(shared, tx),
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
    ascii: bool,
    theme: &Theme,
    motion_on: bool,
) -> io::Result<()> {
    let mut model = Model::new(ascii);
    model.theme = theme.clone();
    model.motion.on = motion_on;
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

pub fn run() -> io::Result<()> {
    let vars = Vars::from_process();
    let cwd = env::current_dir()?;
    let locations = state::locate(Platform::host(), &vars, &cwd);
    let ascii = wants_ascii(|key| vars.get(key));
    let theme = Theme::pick(|key| vars.get(key));
    let motion_on = motion::wanted(|key| vars.get(key));
    let shared = Arc::new(Shared {
        info: Mutex::new(None),
        locations,
        vars,
    });
    let (tx, rx) = mpsc::channel();
    let mut terminal = ratatui::init();
    let _ = execute!(io::stdout(), EnableMouseCapture);
    mouse_off_on_panic(|| {
        let _ = execute!(io::stdout(), DisableMouseCapture);
    });
    let result = event_loop(&mut terminal, &shared, &tx, &rx, ascii, &theme, motion_on);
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
    fn each_screen_reads_its_own_route() {
        assert_eq!(target(Screen::Overview, None).as_deref(), Ok("/home"));
        assert_eq!(
            target(Screen::Brief, None).as_deref(),
            Ok("/recommendations")
        );
        assert_eq!(target(Screen::Changes, None).as_deref(), Ok("/changes"));
        assert_eq!(target(Screen::Record, None).as_deref(), Ok("/track-record"));
        assert_eq!(target(Screen::Data, None).as_deref(), Ok("/readiness"));
        assert_eq!(
            target(Screen::Campaign, Some("c1")).as_deref(),
            Ok("/campaigns/c1")
        );
        assert_eq!(
            target(Screen::Segments, Some("c1")).as_deref(),
            Ok("/segments/c1")
        );
    }

    #[test]
    fn a_campaign_route_needs_an_open_campaign_with_a_key_a_path_can_hold() {
        assert!(target(Screen::Campaign, None).is_err());
        assert!(target(Screen::Segments, Some("a/b")).is_err());
    }
}
