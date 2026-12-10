use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};

use crate::model::Screen;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[cfg_attr(kani, derive(kani::Arbitrary))]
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
    Approve,
    Reject,
    Upload,
    Flip,
    Accept,
    Cancel,
    Platform,
    Mapping,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SheetKeys {
    Confirm,
    Path,
    Review,
    Working,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Live {
    pub rows: bool,
    pub horizons: bool,
}

impl Action {
    pub fn is_live(self, live: Live) -> bool {
        match self {
            Action::Up
            | Action::Down
            | Action::First
            | Action::Last
            | Action::Open
            | Action::Approve
            | Action::Reject => live.rows,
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
    Sheet(SheetKeys),
}

impl Scope {
    fn covers(self, screen: Screen) -> bool {
        match self {
            Scope::Global => true,
            Scope::Drilled => screen.is_drill(),
            Scope::On(found) => found == screen,
            Scope::Sheet(_) => false,
        }
    }

    fn rank(self) -> u8 {
        match self {
            Scope::Global => 0,
            Scope::Drilled => 1,
            Scope::On(_) | Scope::Sheet(_) => 2,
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
        scope: Scope::On(Screen::Brief),
        chords: &[Chord::Char('a')],
        keys: "a",
        does: "approve the selected advice",
        action: Action::Approve,
        hint: Some("a approve"),
        weight: 6,
    },
    Binding {
        scope: Scope::On(Screen::Brief),
        chords: &[Chord::Char('x')],
        keys: "x",
        does: "reject the selected advice",
        action: Action::Reject,
        hint: Some("x reject"),
        weight: 6,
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
        chords: &[Chord::Char('u')],
        keys: "u",
        does: "upload a file",
        action: Action::Upload,
        hint: Some("u upload"),
        weight: 5,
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

const FLIP: &[Chord] = &[
    Chord::Code(KeyCode::Left),
    Chord::Code(KeyCode::Right),
    Chord::Code(KeyCode::Tab),
    Chord::Code(KeyCode::BackTab),
];

const fn sheet_binding(
    kind: SheetKeys,
    chords: &'static [Chord],
    keys: &'static str,
    does: &'static str,
    action: Action,
    hint: Option<&'static str>,
    weight: u8,
) -> Binding {
    Binding {
        scope: Scope::Sheet(kind),
        chords,
        keys,
        does,
        action,
        hint,
        weight,
    }
}

const ENTER: &[Chord] = &[Chord::Code(KeyCode::Enter)];
const ESC: &[Chord] = &[Chord::Code(KeyCode::Esc)];

pub const SHEET_BINDINGS: &[Binding] = &[
    sheet_binding(
        SheetKeys::Confirm,
        FLIP,
        "Left, Right or Tab",
        "move between cancel and the decision",
        Action::Flip,
        Some("Tab choose"),
        5,
    ),
    sheet_binding(
        SheetKeys::Confirm,
        ENTER,
        "Enter",
        "do the focused choice",
        Action::Accept,
        Some("Enter do it"),
        8,
    ),
    sheet_binding(
        SheetKeys::Confirm,
        ESC,
        "Esc",
        "cancel",
        Action::Cancel,
        Some("Esc cancel"),
        9,
    ),
    sheet_binding(
        SheetKeys::Path,
        ENTER,
        "Enter",
        "preview the file",
        Action::Accept,
        Some("Enter preview"),
        8,
    ),
    sheet_binding(
        SheetKeys::Path,
        ESC,
        "Esc",
        "cancel",
        Action::Cancel,
        Some("Esc cancel"),
        9,
    ),
    sheet_binding(
        SheetKeys::Review,
        FLIP,
        "Left, Right or Tab",
        "move between reject and upload",
        Action::Flip,
        Some("Tab choose"),
        5,
    ),
    sheet_binding(
        SheetKeys::Review,
        &[Chord::Char('p')],
        "p",
        "change the platform",
        Action::Platform,
        Some("p platform"),
        4,
    ),
    sheet_binding(
        SheetKeys::Review,
        &[Chord::Char('m')],
        "m",
        "edit a mapping (script command only)",
        Action::Mapping,
        Some("m mapping"),
        3,
    ),
    sheet_binding(
        SheetKeys::Review,
        ENTER,
        "Enter",
        "do the focused choice",
        Action::Accept,
        Some("Enter do it"),
        8,
    ),
    sheet_binding(
        SheetKeys::Review,
        ESC,
        "Esc",
        "reject the file",
        Action::Cancel,
        Some("Esc reject"),
        9,
    ),
    sheet_binding(
        SheetKeys::Working,
        ENTER,
        "Enter",
        "open the overview when it is done",
        Action::Accept,
        Some("Enter overview"),
        8,
    ),
    sheet_binding(
        SheetKeys::Working,
        ESC,
        "Esc",
        "keep working while it runs",
        Action::Cancel,
        Some("Esc close"),
        9,
    ),
];

pub fn resolve_sheet(event: &KeyEvent, kind: SheetKeys) -> Option<Action> {
    if Chord::Ctrl('c').matches(event) {
        return Some(Action::ForceQuit);
    }
    SHEET_BINDINGS
        .iter()
        .filter(|binding| binding.scope == Scope::Sheet(kind))
        .find(|binding| binding.chords.iter().any(|chord| chord.matches(event)))
        .map(|binding| binding.action)
}

pub fn sheet_bindings(kind: SheetKeys) -> impl Iterator<Item = &'static Binding> {
    SHEET_BINDINGS
        .iter()
        .filter(move |binding| binding.scope == Scope::Sheet(kind))
}

pub fn sheet_chips(kind: SheetKeys) -> Vec<Chip> {
    sheet_bindings(kind)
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
        .chain(SHEET_BINDINGS)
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
            ["b", "Enter", "j", "k", "u", "F5", "?", "q"]
        );
        assert_eq!(
            keys(Screen::Brief, ALL),
            ["a", "x", "j", "k", "u", "F5", "?", "q"]
        );
        assert_eq!(
            keys(Screen::Changes, ALL),
            ["Enter", "j", "k", "u", "F5", "?", "q"]
        );
        assert_eq!(
            keys(Screen::Campaign, ALL),
            ["Tab", "h/l", "Esc", "j", "k", "u", "F5", "?", "q"]
        );
        assert_eq!(
            keys(Screen::Segments, ALL),
            ["Tab", "Esc", "j", "k", "u", "F5", "?", "q"]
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
        assert_eq!(keys(Screen::Overview, NONE), ["b", "u", "F5", "?", "q"]);
        assert_eq!(keys(Screen::Brief, NONE), ["u", "F5", "?", "q"]);
        assert_eq!(keys(Screen::Changes, NONE), ["u", "F5", "?", "q"]);
        assert_eq!(
            keys(Screen::Campaign, NONE),
            ["Tab", "Esc", "u", "F5", "?", "q"]
        );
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

    #[test]
    fn every_sheet_chip_describes_itself_and_the_sheet_keys_never_reach_a_screen() {
        for kind in [
            SheetKeys::Confirm,
            SheetKeys::Path,
            SheetKeys::Review,
            SheetKeys::Working,
        ] {
            for chip in sheet_chips(kind) {
                assert!(describe(chip.action).is_some(), "{chip:?}");
            }
        }
        for binding in SHEET_BINDINGS {
            for screen in Screen::ALL {
                assert!(!binding.scope.covers(screen));
            }
        }
        let enter = KeyEvent::new(KeyCode::Enter, KeyModifiers::NONE);
        assert_eq!(resolve(&enter, Screen::Brief), None);
    }

    #[test]
    fn a_confirm_sheet_binds_no_letter_so_a_stray_a_x_or_y_means_nothing() {
        for c in ['a', 'x', 'y', 'q', 'u', 'j'] {
            let event = KeyEvent::new(KeyCode::Char(c), KeyModifiers::NONE);
            assert_eq!(resolve_sheet(&event, SheetKeys::Confirm), None, "{c}");
        }
        let enter = KeyEvent::new(KeyCode::Enter, KeyModifiers::NONE);
        assert_eq!(
            resolve_sheet(&enter, SheetKeys::Confirm),
            Some(Action::Accept)
        );
    }

    #[test]
    fn the_path_sheet_keeps_only_enter_and_esc_so_everything_else_is_typed() {
        let bound: Vec<_> = sheet_bindings(SheetKeys::Path)
            .map(|binding| binding.action)
            .collect();
        assert_eq!(bound, [Action::Accept, Action::Cancel]);
        for code in [
            KeyCode::Tab,
            KeyCode::Backspace,
            KeyCode::Char('p'),
            KeyCode::Char('q'),
        ] {
            let event = KeyEvent::new(code, KeyModifiers::NONE);
            assert_eq!(resolve_sheet(&event, SheetKeys::Path), None);
        }
        let ctrl_c = KeyEvent::new(KeyCode::Char('c'), KeyModifiers::CONTROL);
        assert_eq!(
            resolve_sheet(&ctrl_c, SheetKeys::Path),
            Some(Action::ForceQuit)
        );
    }

    #[test]
    fn approve_and_reject_belong_to_the_brief_only() {
        let press = |c: char| KeyEvent::new(KeyCode::Char(c), KeyModifiers::NONE);
        assert_eq!(resolve(&press('a'), Screen::Brief), Some(Action::Approve));
        assert_eq!(resolve(&press('x'), Screen::Brief), Some(Action::Reject));
        for screen in [Screen::Overview, Screen::Changes, Screen::Segments] {
            assert_eq!(resolve(&press('a'), screen), None);
            assert_eq!(resolve(&press('x'), screen), None);
        }
        assert_eq!(resolve(&press('u'), Screen::Data), Some(Action::Upload));
    }
}
