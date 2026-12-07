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

impl Action {
    pub fn needs_rows(self) -> bool {
        matches!(
            self,
            Action::Up | Action::Down | Action::First | Action::Last
        )
    }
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
        does: "jump to the brief",
        action: Action::Go(Screen::Brief),
        hint: Some("b brief"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('j'), Chord::Code(KeyCode::Down)],
        keys: "j or Down",
        does: "move down",
        action: Action::Down,
        hint: Some("j down"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('k'), Chord::Code(KeyCode::Up)],
        keys: "k or Up",
        does: "move up",
        action: Action::Up,
        hint: Some("k up"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('g')],
        keys: "g",
        does: "first row",
        action: Action::First,
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('G')],
        keys: "G",
        does: "last row",
        action: Action::Last,
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('1')],
        keys: "1",
        does: "go to overview",
        action: Action::Go(Screen::Overview),
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('2')],
        keys: "2",
        does: "go to brief",
        action: Action::Go(Screen::Brief),
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Code(KeyCode::F(5)), Chord::Ctrl('r')],
        keys: "F5 or Ctrl+R",
        does: "refresh now",
        action: Action::Refresh,
        hint: Some("F5 refresh"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Code(KeyCode::Esc), Chord::Code(KeyCode::Backspace)],
        keys: "Esc or Backspace",
        does: "close the help",
        action: Action::Back,
        hint: None,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('?'), Chord::Code(KeyCode::F(1))],
        keys: "? or F1",
        does: "help for this screen",
        action: Action::Help,
        hint: Some("? help"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('q')],
        keys: "q",
        does: "close the help, or quit",
        action: Action::Quit,
        hint: Some("q quit"),
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Ctrl('c')],
        keys: "Ctrl+C",
        does: "quit now",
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

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Chip {
    pub key: &'static str,
    pub label: &'static str,
    pub action: Action,
}

pub fn chips(screen: Screen, help_open: bool, has_rows: bool) -> Vec<Chip> {
    if help_open {
        return vec![Chip {
            key: "Esc",
            label: "close",
            action: Action::Back,
        }];
    }
    for_screen(screen)
        .filter(|binding| has_rows || !binding.action.needs_rows())
        .filter_map(|binding| {
            let (key, label) = binding.hint?.split_once(' ')?;
            Some(Chip {
                key,
                label,
                action: binding.action,
            })
        })
        .collect()
}

pub fn describe(action: Action) -> Option<&'static str> {
    BINDINGS
        .iter()
        .find(|binding| binding.action == action)
        .map(|binding| binding.does)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_chip_of_a_screen_is_a_live_binding_with_a_description() {
        for screen in Screen::ALL {
            for chip in chips(screen, false, true) {
                assert!(describe(chip.action).is_some(), "{chip:?}");
            }
        }
        let keys: Vec<_> = chips(Screen::Overview, false, true)
            .iter()
            .map(|chip| chip.key)
            .collect();
        assert_eq!(keys, ["b", "j", "k", "F5", "?", "q"]);
        let brief: Vec<_> = chips(Screen::Brief, false, true)
            .iter()
            .map(|chip| chip.key)
            .collect();
        assert_eq!(brief, ["j", "k", "F5", "?", "q"]);
    }

    #[test]
    fn an_open_help_offers_only_the_way_out() {
        let open = chips(Screen::Overview, true, true);
        assert_eq!(open.len(), 1);
        assert_eq!(open[0].action, Action::Back);
    }

    #[test]
    fn without_rows_the_chips_that_move_a_cursor_are_left_out() {
        let keys: Vec<_> = chips(Screen::Overview, false, false)
            .iter()
            .map(|chip| chip.key)
            .collect();
        assert_eq!(keys, ["b", "F5", "?", "q"]);
        assert!(
            chips(Screen::Brief, false, false)
                .iter()
                .all(|chip| !chip.action.needs_rows())
        );
    }
}
