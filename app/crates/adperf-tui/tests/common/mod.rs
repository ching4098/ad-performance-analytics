#![allow(dead_code)]

use std::fs;
use std::path::PathBuf;

use adperf_client::service::Reply;
use adperf_tui::model::{Answer, Effect, Model, Msg, Screen, ServiceState};
use adperf_tui::reading;
use adperf_tui::update::update;
use adperf_tui::view::view;
use crossterm::event::{KeyCode, KeyEvent, KeyModifiers, MouseButton, MouseEvent, MouseEventKind};
use ratatui::Terminal;
use ratatui::backend::TestBackend;

pub fn fixture(name: &str) -> serde_json::Value {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(format!("{name}.json"));
    let text = fs::read_to_string(&path).unwrap_or_else(|e| panic!("{}: {e}", path.display()));
    serde_json::from_str(&text).expect("fixture is json")
}

pub fn status_served(name: &str) -> u16 {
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

pub fn reply(name: &str) -> Reply {
    Reply {
        status: status_served(name),
        body: fixture(name),
    }
}

pub fn answer(screen: Screen, name: &str, key: &str) -> Answer {
    let key = key.to_owned();
    match screen {
        Screen::Overview => Answer::Overview(reading::home(reply(name))),
        Screen::Brief => Answer::Brief(reading::brief(reply(name))),
        Screen::Changes => Answer::Changes(reading::changes(reply(name))),
        Screen::Record => Answer::Record(reading::record(reply(name))),
        Screen::Data => Answer::Data(reading::data(reply(name))),
        Screen::Campaign => Answer::Campaign {
            key,
            load: reading::campaign(reply(name)),
        },
        Screen::Segments => Answer::Segments {
            key,
            load: reading::segments(reply(name)),
        },
    }
}

pub const PORT: u16 = 54060;

pub struct Session {
    pub model: Model,
    pub effects: Vec<Effect>,
}

impl Session {
    pub fn running() -> Session {
        let mut session = Session {
            model: Model::new(false),
            effects: Vec::new(),
        };
        session.send(Msg::Resize(120, 36));
        session.send(Msg::Service(ServiceState::Running { port: PORT }));
        session
    }

    pub fn send(&mut self, msg: Msg) {
        let model = std::mem::replace(&mut self.model, Model::new(false));
        let (model, effects) = update(model, msg);
        self.model = model;
        self.effects.extend(effects);
    }

    pub fn show(&mut self, screen: Screen, name: &str) {
        match screen {
            Screen::Overview => {}
            Screen::Brief => self.keys("2"),
            Screen::Changes => self.keys("3"),
            Screen::Record => self.keys("4"),
            Screen::Data => self.keys("5"),
            Screen::Campaign | Screen::Segments => {
                let key = fixture(name)["data"]["subject"]["key"]
                    .as_str()
                    .unwrap_or("c1")
                    .to_owned();
                self.open(&key);
                if screen == Screen::Segments {
                    self.key(KeyCode::Tab);
                }
            }
        }
        self.load(screen, name);
    }

    pub fn load_uploads(&mut self, name: &str) {
        self.send(Msg::Answer(Box::new(Answer::Uploads(reading::uploads(
            reply(name),
        )))));
        self.settle();
    }

    pub fn open(&mut self, key: &str) {
        if self.model.overview.load.answer().is_none() {
            self.load(Screen::Overview, "home_ready");
        }
        let at = self
            .model
            .overview
            .load
            .answer()
            .and_then(|home| {
                home.data
                    .campaigns
                    .iter()
                    .position(|row| row.subject.key == key)
            })
            .unwrap_or_else(|| panic!("no campaign {key} on the overview"));
        self.keys("g");
        for _ in 0..at {
            self.key(KeyCode::Down);
        }
        self.key(KeyCode::Enter);
    }

    pub fn load(&mut self, screen: Screen, name: &str) {
        self.load_animating(screen, name);
        self.settle();
    }

    pub fn load_animating(&mut self, screen: Screen, name: &str) {
        let key = self
            .model
            .drill
            .as_ref()
            .map_or(String::new(), |drill| drill.key.clone());
        self.send(Msg::Answer(Box::new(answer(screen, name, &key))));
    }

    pub fn ticks(&mut self, count: u32) {
        for _ in 0..count {
            self.send(Msg::Tick);
        }
    }

    pub fn settle(&mut self) {
        self.ticks(12);
    }

    pub fn mouse(&mut self, kind: MouseEventKind, column: u16, row: u16) {
        self.send(Msg::Mouse(MouseEvent {
            kind,
            column,
            row,
            modifiers: KeyModifiers::NONE,
        }));
    }

    pub fn click(&mut self, column: u16, row: u16) {
        self.mouse(MouseEventKind::Down(MouseButton::Left), column, row);
    }

    pub fn find(&self, needle: &str) -> (u16, u16) {
        let lines = self.lines(self.model.size.0, self.model.size.1);
        lines
            .iter()
            .enumerate()
            .find_map(|(y, line)| {
                line.find(needle)
                    .map(|byte| (line[..byte].chars().count() as u16, y as u16))
            })
            .unwrap_or_else(|| {
                panic!(
                    "no {needle:?} in
{}",
                    lines.join(
                        "
"
                    )
                )
            })
    }

    pub fn buffer(&self) -> ratatui::buffer::Buffer {
        let (width, height) = self.model.size;
        let mut terminal = Terminal::new(TestBackend::new(width, height)).expect("terminal");
        terminal
            .draw(|frame| view(&self.model, frame))
            .expect("draw");
        terminal.backend().buffer().clone()
    }

    pub fn cell(&self, x: u16, y: u16) -> ratatui::buffer::Cell {
        self.buffer()[(x, y)].clone()
    }

    pub fn key(&mut self, code: KeyCode) {
        self.send(Msg::Key(KeyEvent::new(code, KeyModifiers::NONE)));
    }

    pub fn keys(&mut self, typed: &str) {
        for c in typed.chars() {
            self.key(KeyCode::Char(c));
        }
    }

    pub fn screen(&self, width: u16, height: u16) -> String {
        let mut terminal = Terminal::new(TestBackend::new(width, height)).expect("terminal");
        terminal
            .draw(|frame| view(&self.model, frame))
            .expect("draw");
        let buffer = terminal.backend().buffer().clone();
        (0..height)
            .map(|y| {
                (0..width)
                    .map(|x| buffer[(x, y)].symbol().to_owned())
                    .collect::<String>()
                    .trim_end()
                    .to_owned()
            })
            .collect::<Vec<_>>()
            .join("\n")
    }

    pub fn snapshot(&self, name: &str, width: u16, height: u16) -> PathBuf {
        let dir = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join("snapshots");
        fs::create_dir_all(&dir).expect("snapshot dir");
        let path = dir.join(format!("{name}.txt"));
        fs::write(&path, self.screen(width, height)).expect("write snapshot");
        path
    }

    pub fn lines(&self, width: u16, height: u16) -> Vec<String> {
        self.screen(width, height)
            .lines()
            .map(str::to_owned)
            .collect()
    }
}

pub fn line_with<'a>(lines: &'a [String], needle: &str) -> &'a str {
    lines
        .iter()
        .find(|l| l.contains(needle))
        .unwrap_or_else(|| panic!("no line holds {needle:?} in\n{}", lines.join("\n")))
}
