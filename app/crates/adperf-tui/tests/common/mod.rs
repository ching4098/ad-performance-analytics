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
        "state_computing" | "state_stale" => 202,
        _ => 200,
    }
}

pub fn reply(name: &str) -> Reply {
    Reply {
        status: status_served(name),
        body: fixture(name),
    }
}

pub fn answer(screen: Screen, name: &str) -> Answer {
    match screen {
        Screen::Overview => Answer::Overview(reading::home(reply(name))),
        Screen::Brief => Answer::Brief(reading::brief(reply(name))),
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

    pub fn load(&mut self, screen: Screen, name: &str) {
        self.load_animating(screen, name);
        self.settle();
    }

    pub fn load_animating(&mut self, screen: Screen, name: &str) {
        self.send(Msg::Answer(answer(screen, name)));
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
