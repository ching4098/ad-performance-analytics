use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};

use crate::model::Screen;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    Up,
    Down,
    First,
    Last,
    Go(Screen),
    Refresh,
    Help,
    Back,
    Quit,
    ForceQuit,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Scope {
    Global,
    On(Screen),
}

#[derive(Clone, Copy, Debug)]
pub enum Chord {
    Char(char),
    Code(KeyCode),
    Ctrl(char),
}

impl Chord {
    fn matches(self, event: &KeyEvent) -> bool {
        let ctrl = event.modifiers.contains(KeyModifiers::CONTROL);
        match self {
            Chord::Char(c) => !ctrl && event.code == KeyCode::Char(c),
            Chord::Code(code) => event.code == code,
            Chord::Ctrl(c) => ctrl && event.code == KeyCode::Char(c),
        }
    }
}

pub struct Binding {
    pub scope: Scope,
    pub chords: &'static [Chord],
    pub keys: &'static str,
    pub does: &'static str,
    pub action: Action,
    pub hint: Option<&'static str>,
}

pub const BINDINGS: &[Binding] = &[
    Binding {
        scope: Scope::On(Screen::Overview),
        chords: &[Chord::Char('b')],
        keys: "b",
        does: "Jump to the Brief",
        action: Action::Go(Screen::Brief),
        hint: Some("b Brief"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('j'), Chord::Code(KeyCode::Down)],
        keys: "j or Down",
        does: "Move down",
        action: Action::Down,
        hint: Some("j/k Move"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('k'), Chord::Code(KeyCode::Up)],
        keys: "k or Up",
        does: "Move up",
        action: Action::Up,
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('g')],
        keys: "g",
        does: "First row",
        action: Action::First,
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('G')],
        keys: "G",
        does: "Last row",
        action: Action::Last,
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('1')],
        keys: "1",
        does: "Go to Overview",
        action: Action::Go(Screen::Overview),
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('2')],
        keys: "2",
        does: "Go to Brief",
        action: Action::Go(Screen::Brief),
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Code(KeyCode::F(5)), Chord::Ctrl('r')],
        keys: "F5 or Ctrl+R",
        does: "Refresh now",
        action: Action::Refresh,
        hint: Some("F5 Refresh"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Code(KeyCode::Esc), Chord::Code(KeyCode::Backspace)],
        keys: "Esc or Backspace",
        does: "Close the help",
        action: Action::Back,
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('?'), Chord::Code(KeyCode::F(1))],
        keys: "? or F1",
        does: "Help for this screen",
        action: Action::Help,
        hint: Some("? Help"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('q')],
        keys: "q",
        does: "Close the help, or quit",
        action: Action::Quit,
        hint: Some("q Quit"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Ctrl('c')],
        keys: "Ctrl+C",
        does: "Quit now",
        action: Action::ForceQuit,
        hint: None,
    },
];

pub fn resolve(event: &KeyEvent, screen: Screen) -> Option<Action> {
    let found = |wanted: Scope| {
        BINDINGS
            .iter()
            .filter(|binding| binding.scope == wanted)
            .find(|binding| binding.chords.iter().any(|chord| chord.matches(event)))
            .map(|binding| binding.action)
    };
    found(Scope::On(screen)).or_else(|| found(Scope::Global))
}

pub fn for_screen(screen: Screen) -> impl Iterator<Item = &'static Binding> {
    BINDINGS
        .iter()
        .filter(move |binding| binding.scope == Scope::Global || binding.scope == Scope::On(screen))
}

pub fn hints(screen: Screen) -> String {
    for_screen(screen)
        .filter_map(|binding| binding.hint)
        .collect::<Vec<_>>()
        .join("   ")
}
