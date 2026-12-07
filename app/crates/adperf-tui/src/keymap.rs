use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};

use crate::model::Screen;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    Up,
    Down,
    First,
    Last,
    Go(Screen),
    Open,
    PrevHorizon,
    NextHorizon,
    Refresh,
    Help,
    Back,
    Quit,
    ForceQuit,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Live {
    pub rows: bool,
    pub horizons: bool,
}

impl Action {
    pub fn is_live(self, live: Live) -> bool {
        match self {
            Action::Up | Action::Down | Action::First | Action::Last | Action::Open => live.rows,
            Action::PrevHorizon | Action::NextHorizon => live.horizons,
            _ => true,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Scope {
    Global,
    Drilled,
    On(Screen),
}

impl Scope {
    fn covers(self, screen: Screen) -> bool {
        match self {
            Scope::Global => true,
            Scope::Drilled => screen.is_drill(),
            Scope::On(found) => found == screen,
        }
    }

    fn rank(self) -> u8 {
        match self {
            Scope::Global => 0,
            Scope::Drilled => 1,
            Scope::On(_) => 2,
        }
    }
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
    pub weight: u8,
}

const OPEN: &str = "open the selected campaign";

pub const BINDINGS: &[Binding] = &[
    Binding {
        scope: Scope::On(Screen::Overview),
        chords: &[Chord::Char('b')],
        keys: "b",
        does: "jump to the brief",
        action: Action::Go(Screen::Brief),
        hint: Some("b brief"),
        weight: 7,
    },
    Binding {
        scope: Scope::On(Screen::Overview),
        chords: &[Chord::Code(KeyCode::Enter)],
        keys: "Enter",
        does: OPEN,
        action: Action::Open,
        hint: Some("Enter open"),
        weight: 7,
    },
    Binding {
        scope: Scope::On(Screen::Changes),
        chords: &[Chord::Code(KeyCode::Enter)],
        keys: "Enter",
        does: OPEN,
        action: Action::Open,
        hint: Some("Enter open"),
        weight: 7,
    },
    Binding {
        scope: Scope::On(Screen::Campaign),
        chords: &[Chord::Code(KeyCode::Tab), Chord::Code(KeyCode::BackTab)],
        keys: "Tab or Shift+Tab",
        does: "show the segments tab",
        action: Action::Go(Screen::Segments),
        hint: Some("Tab segments"),
        weight: 7,
    },
    Binding {
        scope: Scope::On(Screen::Segments),
        chords: &[Chord::Code(KeyCode::Tab), Chord::Code(KeyCode::BackTab)],
        keys: "Tab or Shift+Tab",
        does: "show the days tab",
        action: Action::Go(Screen::Campaign),
        hint: Some("Tab days"),
        weight: 7,
    },
    Binding {
        scope: Scope::On(Screen::Campaign),
        chords: &[Chord::Char('h'), Chord::Char('[')],
        keys: "h or [",
        does: "earlier horizon",
        action: Action::PrevHorizon,
        hint: None,
        weight: 7,
    },
    Binding {
        scope: Scope::On(Screen::Campaign),
        chords: &[Chord::Char('l'), Chord::Char(']')],
        keys: "l or ]",
        does: "later horizon",
        action: Action::NextHorizon,
        hint: Some("h/l horizon"),
        weight: 7,
    },
    Binding {
        scope: Scope::Drilled,
        chords: &[Chord::Code(KeyCode::Esc), Chord::Code(KeyCode::Backspace)],
        keys: "Esc or Backspace",
        does: "back to where you came from",
        action: Action::Back,
        hint: Some("Esc back"),
        weight: 8,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('j'), Chord::Code(KeyCode::Down)],
        keys: "j or Down",
        does: "move down",
        action: Action::Down,
        hint: Some("j down"),
        weight: 3,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('k'), Chord::Code(KeyCode::Up)],
        keys: "k or Up",
        does: "move up",
        action: Action::Up,
        hint: Some("k up"),
        weight: 3,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('g')],
        keys: "g",
        does: "first row",
        action: Action::First,
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('G')],
        keys: "G",
        does: "last row",
        action: Action::Last,
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('1')],
        keys: "1",
        does: "go to overview",
        action: Action::Go(Screen::Overview),
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('2')],
        keys: "2",
        does: "go to brief",
        action: Action::Go(Screen::Brief),
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('3')],
        keys: "3",
        does: "go to changes",
        action: Action::Go(Screen::Changes),
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('4')],
        keys: "4",
        does: "go to record",
        action: Action::Go(Screen::Record),
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('5')],
        keys: "5",
        does: "go to data",
        action: Action::Go(Screen::Data),
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Code(KeyCode::F(5)), Chord::Ctrl('r')],
        keys: "F5 or Ctrl+R",
        does: "refresh now",
        action: Action::Refresh,
        hint: Some("F5 refresh"),
        weight: 2,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Code(KeyCode::Esc), Chord::Code(KeyCode::Backspace)],
        keys: "Esc or Backspace",
        does: "close the help",
        action: Action::Back,
        hint: None,
        weight: 0,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('?'), Chord::Code(KeyCode::F(1))],
        keys: "? or F1",
        does: "help for this screen",
        action: Action::Help,
        hint: Some("? help"),
        weight: 9,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Char('q')],
        keys: "q",
        does: "close the help, or quit",
        action: Action::Quit,
        hint: Some("q quit"),
        weight: 9,
    },
    Binding {
        scope: Scope::Global,
        chords: &[Chord::Ctrl('c')],
        keys: "Ctrl+C",
        does: "quit now",
        action: Action::ForceQuit,
        hint: None,
        weight: 0,
    },
];

pub fn resolve(event: &KeyEvent, screen: Screen) -> Option<Action> {
    BINDINGS
        .iter()
        .filter(|binding| binding.scope.covers(screen))
        .filter(|binding| binding.chords.iter().any(|chord| chord.matches(event)))
        .max_by_key(|binding| binding.scope.rank())
        .map(|binding| binding.action)
}

pub fn for_screen(screen: Screen) -> impl Iterator<Item = &'static Binding> {
    BINDINGS.iter().filter(move |binding| {
        binding.scope.covers(screen)
            && !BINDINGS.iter().any(|other| {
                other.scope.covers(screen)
                    && other.scope.rank() > binding.scope.rank()
                    && other.action == binding.action
            })
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Chip {
    pub key: &'static str,
    pub label: &'static str,
    pub action: Action,
    pub weight: u8,
}

pub fn chips(screen: Screen, help_open: bool, live: Live) -> Vec<Chip> {
    if help_open {
        return vec![Chip {
            key: "Esc",
            label: "close",
            action: Action::Back,
            weight: 9,
        }];
    }
    for_screen(screen)
        .filter(|binding| binding.action.is_live(live))
        .filter_map(|binding| {
            let (key, label) = binding.hint?.split_once(' ')?;
            Some(Chip {
                key,
                label,
                action: binding.action,
                weight: binding.weight,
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

    const ALL: Live = Live {
        rows: true,
        horizons: true,
    };
    const NONE: Live = Live {
        rows: false,
        horizons: false,
    };

    fn keys(screen: Screen, live: Live) -> Vec<&'static str> {
        chips(screen, false, live)
            .iter()
            .map(|chip| chip.key)
            .collect()
    }

    #[test]
    fn every_chip_of_a_screen_is_a_live_binding_with_a_description() {
        for screen in Screen::ALL {
            for chip in chips(screen, false, ALL) {
                assert!(describe(chip.action).is_some(), "{chip:?}");
            }
        }
        assert_eq!(
            keys(Screen::Overview, ALL),
            ["b", "Enter", "j", "k", "F5", "?", "q"]
        );
        assert_eq!(keys(Screen::Brief, ALL), ["j", "k", "F5", "?", "q"]);
        assert_eq!(
            keys(Screen::Changes, ALL),
            ["Enter", "j", "k", "F5", "?", "q"]
        );
        assert_eq!(
            keys(Screen::Campaign, ALL),
            ["Tab", "h/l", "Esc", "j", "k", "F5", "?", "q"]
        );
        assert_eq!(
            keys(Screen::Segments, ALL),
            ["Tab", "Esc", "j", "k", "F5", "?", "q"]
        );
    }

    #[test]
    fn an_open_help_offers_only_the_way_out() {
        let open = chips(Screen::Overview, true, ALL);
        assert_eq!(open.len(), 1);
        assert_eq!(open[0].action, Action::Back);
    }

    #[test]
    fn without_rows_the_chips_that_move_or_open_are_left_out() {
        assert_eq!(keys(Screen::Overview, NONE), ["b", "F5", "?", "q"]);
        assert_eq!(keys(Screen::Changes, NONE), ["F5", "?", "q"]);
        assert_eq!(keys(Screen::Campaign, NONE), ["Tab", "Esc", "F5", "?", "q"]);
    }

    #[test]
    fn the_horizon_chip_shows_only_when_there_is_a_horizon_to_move_to() {
        let one = Live {
            rows: true,
            horizons: false,
        };
        assert!(!keys(Screen::Campaign, one).contains(&"h/l"));
        assert!(keys(Screen::Campaign, ALL).contains(&"h/l"));
    }

    #[test]
    fn a_drill_screen_goes_back_with_esc_and_other_screens_keep_the_global_meaning() {
        let esc = KeyEvent::new(KeyCode::Esc, KeyModifiers::NONE);
        assert_eq!(resolve(&esc, Screen::Campaign), Some(Action::Back));
        assert_eq!(describe(Action::Back), Some("back to where you came from"));
        let help_rows: Vec<_> = for_screen(Screen::Campaign)
            .filter(|binding| binding.action == Action::Back)
            .collect();
        assert_eq!(help_rows.len(), 1);
        let overview: Vec<_> = for_screen(Screen::Overview)
            .filter(|binding| binding.action == Action::Back)
            .map(|binding| binding.does)
            .collect();
        assert_eq!(overview, ["close the help"]);
    }

    #[test]
    fn h_l_and_the_brackets_move_the_horizon_only_on_the_campaign() {
        let press = |c: char| KeyEvent::new(KeyCode::Char(c), KeyModifiers::NONE);
        assert_eq!(
            resolve(&press('l'), Screen::Campaign),
            Some(Action::NextHorizon)
        );
        assert_eq!(
            resolve(&press('['), Screen::Campaign),
            Some(Action::PrevHorizon)
        );
        assert_eq!(resolve(&press('l'), Screen::Segments), None);
        assert_eq!(resolve(&press('r'), Screen::Campaign), None);
    }

    #[test]
    fn digits_one_to_five_go_to_the_tabs_and_none_go_to_a_drill_screen() {
        for (c, screen) in [
            ('1', Screen::Overview),
            ('2', Screen::Brief),
            ('3', Screen::Changes),
            ('4', Screen::Record),
            ('5', Screen::Data),
        ] {
            let event = KeyEvent::new(KeyCode::Char(c), KeyModifiers::NONE);
            assert_eq!(resolve(&event, Screen::Overview), Some(Action::Go(screen)));
        }
        for c in ['6', '0'] {
            let event = KeyEvent::new(KeyCode::Char(c), KeyModifiers::NONE);
            assert_eq!(resolve(&event, Screen::Overview), None);
        }
    }
}
