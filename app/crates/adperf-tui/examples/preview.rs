use std::env;
use std::fs;
use std::io;
use std::path::PathBuf;
use std::process::ExitCode;
use std::time::{Duration, Instant};

use adperf_client::service::Reply;
use adperf_client::upload::{Overrides, UploadPlatform, Uploads, validate};
use adperf_tui::model::{Answer, Model, Msg, Screen, ServiceState};
use adperf_tui::motion::TICK;
use adperf_tui::reading;
use adperf_tui::theme::Theme;
use adperf_tui::update::update;
use adperf_tui::upload::UploadMsg;
use adperf_tui::view::view;
use crossterm::event::{
    self, DisableMouseCapture, EnableMouseCapture, Event, KeyCode, KeyEvent, KeyEventKind,
    KeyModifiers,
};
use crossterm::execute;

const USAGE: &str = "usage: cargo run -p adperf-tui --example preview -- <screen: overview|brief|changes|record|data|campaign|segments> <fixture> [ascii] [plain] [--still] [--sheet <approve|reject|path|review:upload_preview_clean|review:upload_preview_warning|review:upload_preview_blocked|review:upload_preview_mapped|review:upload_preview_already_loaded>]";

fn status_served(name: &str) -> u16 {
    match name {
        "state_failed" => 500,
        "state_computing"
        | "state_stale"
        | "state_stale_changes"
        | "state_stale_campaign"
        | "state_stale_segments"
        | "state_stale_record"
        | "state_stale_data" => 202,
        _ => 200,
    }
}

fn read_fixture(name: &str) -> Result<Reply, String> {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(format!("{name}.json"));
    let text = fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let body = serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))?;
    Ok(Reply {
        status: status_served(name),
        body,
    })
}

fn pick_screen(name: &str) -> Result<Screen, String> {
    Screen::ALL
        .into_iter()
        .find(|screen| screen.title() == name)
        .ok_or_else(|| {
            "unknown screen, one of overview, brief, changes, record, data, campaign or segments"
                .to_owned()
        })
}

fn build(args: &[String]) -> Result<Model, String> {
    let [screen, fixture, rest @ ..] = args else {
        return Err(USAGE.to_owned());
    };
    let flag = |name: &str| rest.iter().any(|arg| arg == name);
    let screen = pick_screen(screen)?;
    let reply = read_fixture(fixture)?;
    let mut model = Model::new(flag("ascii"));
    if flag("plain") {
        model.theme = Theme::plain();
    }
    model.motion.on = !flag("--still") && !model.theme.is_plain();
    let subject = &reply.body["data"]["subject"];
    let key = subject["key"].as_str().unwrap_or("c1").to_owned();
    let name = subject["name"].as_str().unwrap_or(&key).to_owned();
    if screen.is_drill() {
        model.open_campaign(key.clone(), name);
        model.drill.as_mut().expect("drill is open").view = screen;
    }
    model.screen = screen;
    model.focus = screen.list();
    let answer = match screen {
        Screen::Overview => Answer::Overview(reading::home(reply)),
        Screen::Brief => Answer::Brief(reading::brief(reply)),
        Screen::Changes => Answer::Changes(reading::changes(reply)),
        Screen::Record => Answer::Record(reading::record(reply)),
        Screen::Data => Answer::Data(reading::data(reply)),
        Screen::Campaign => Answer::Campaign {
            key,
            load: reading::campaign(reply),
        },
        Screen::Segments => Answer::Segments {
            key,
            load: reading::segments(reply),
        },
    };
    let (model, _) = update(model, Msg::Service(ServiceState::Running { port: 0 }));
    let (model, _) = update(model, Msg::Answer(Box::new(answer)));
    match rest.iter().position(|arg| arg == "--sheet") {
        Some(at) => open_sheet(model, rest.get(at + 1).map(String::as_str)),
        None => Ok(model),
    }
}

fn press(model: Model, code: KeyCode) -> Model {
    update(model, Msg::Key(KeyEvent::new(code, KeyModifiers::NONE))).0
}

fn open_sheet(mut model: Model, spec: Option<&str>) -> Result<Model, String> {
    match spec {
        Some("approve") => Ok(press(model, KeyCode::Char('a'))),
        Some("reject") => Ok(press(model, KeyCode::Char('x'))),
        Some("path") => Ok(press(model, KeyCode::Char('u'))),
        Some(review) if review.starts_with("review:") => {
            let fixture = &review["review:".len()..];
            let export = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                .join("../../fixtures/exports/meta-clean.csv");
            let export =
                fs::canonicalize(&export).map_err(|e| format!("{}: {e}", export.display()))?;
            let mut uploads = Uploads::default();
            let chosen = uploads.hold(validate(&export).map_err(|e| format!("{e:?}"))?);
            let generation = uploads
                .preview_body(&chosen.handle, &Overrides::default(), UploadPlatform::Auto)
                .map_err(|e| format!("{e:?}"))?
                .generation;
            model = press(model, KeyCode::Char('u'));
            let path = export.to_string_lossy().into_owned();
            for c in path.chars() {
                model = press(model, KeyCode::Char(c));
            }
            model = press(model, KeyCode::Enter);
            let messages = [
                UploadMsg::Chosen {
                    path,
                    result: Ok(chosen.clone()),
                },
                UploadMsg::Issued {
                    handle: chosen.handle.clone(),
                    generation,
                },
                UploadMsg::Previewed {
                    handle: chosen.handle,
                    generation,
                    load: Box::new(reading::upload_preview(read_fixture(fixture)?)),
                },
            ];
            for message in messages {
                model = update(model, Msg::Upload(Box::new(message))).0;
            }
            Ok(model)
        }
        _ => Err(USAGE.to_owned()),
    }
}

fn run(mut model: Model) -> io::Result<()> {
    let mut terminal = ratatui::init();
    execute!(io::stdout(), EnableMouseCapture)?;
    adperf_tui::edge::mouse_off_on_panic(|| {
        let _ = execute!(io::stdout(), DisableMouseCapture);
    });
    let size = terminal.size()?;
    model.size = (size.width, size.height);
    let result = (|| {
        let mut last_tick = Instant::now();
        loop {
            terminal.draw(|frame| view(&model, frame))?;
            let wait = model.cadence().unwrap_or(Duration::from_millis(250));
            let wait = wait.saturating_sub(last_tick.elapsed());
            let msg = if event::poll(wait)? {
                match event::read()? {
                    Event::Key(key) if key.kind == KeyEventKind::Press => {
                        let quit = key.code == KeyCode::Char('q')
                            || (key.code == KeyCode::Char('c')
                                && key.modifiers.contains(KeyModifiers::CONTROL));
                        if quit && model.overlay.is_none() && model.sheet.is_none() {
                            return Ok(());
                        }
                        Msg::Key(key)
                    }
                    Event::Mouse(mouse) => Msg::Mouse(mouse),
                    Event::Resize(width, height) => Msg::Resize(width, height),
                    _ => continue,
                }
            } else if model.cadence().is_some() {
                let steps = last_tick.elapsed().as_millis() / TICK.as_millis();
                for _ in 1..steps.clamp(1, 8) {
                    model.step();
                }
                last_tick = Instant::now();
                Msg::Tick
            } else {
                continue;
            };
            model = update(model, msg).0;
        }
    })();
    execute!(io::stdout(), DisableMouseCapture)?;
    ratatui::restore();
    result
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    let model = match build(&args) {
        Ok(model) => model,
        Err(message) => {
            eprintln!("{message}");
            return ExitCode::FAILURE;
        }
    };
    match run(model) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("preview: {error}");
            ExitCode::FAILURE
        }
    }
}
