mod common;

use std::time::Duration;

use adperf_client::startup::{Failure, Step};
use adperf_tui::model::{Effect, Load, Model, Msg, Overlay, Screen, ServiceState};
use adperf_tui::update::{RECHECK, update};
use common::{PORT, Session};
use crossterm::event::KeyCode;

fn fetch(screen: Screen) -> Effect {
    Effect::Fetch {
        screen,
        after: None,
    }
}

#[test]
fn a_new_model_starts_on_the_overview_with_nothing_loaded() {
    let model = Model::new(false);
    assert_eq!(model.screen, Screen::Overview);
    assert!(model.overview.load.is_loading());
    assert!(model.brief.load.is_loading());
    assert!(!model.is_running());
}

#[test]
fn a_running_service_asks_for_the_overview_once() {
    let (model, effects) = update(
        Model::new(false),
        Msg::Service(ServiceState::Running { port: PORT }),
    );
    assert!(model.is_running());
    assert_eq!(effects, vec![fetch(Screen::Overview)]);
}

#[test]
fn a_starting_or_failed_service_asks_for_nothing() {
    let (_, effects) = update(
        Model::new(false),
        Msg::Service(ServiceState::Starting(Step::Launching)),
    );
    assert!(effects.is_empty());
}

#[test]
fn going_to_the_brief_reads_it_once_and_not_again_when_it_is_loaded() {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session.effects.clear();
    session.keys("2");
    assert_eq!(session.model.screen, Screen::Brief);
    assert_eq!(session.effects, vec![fetch(Screen::Brief)]);
    session.load(Screen::Brief, "brief_ready");
    session.effects.clear();
    session.keys("12");
    assert!(session.effects.is_empty());
}

#[test]
fn b_on_the_overview_jumps_to_the_brief_but_not_elsewhere() {
    let mut session = Session::running();
    session.keys("b");
    assert_eq!(session.model.screen, Screen::Brief);
    let before = session.effects.len();
    session.keys("b");
    assert_eq!(session.model.screen, Screen::Brief);
    assert_eq!(session.effects.len(), before);
}

#[test]
fn a_computing_or_stale_answer_is_read_again_after_a_pause_and_a_ready_one_is_not() {
    let mut session = Session::running();
    session.effects.clear();
    session.load(Screen::Overview, "state_computing");
    session.load(Screen::Overview, "state_stale");
    let again = Effect::Fetch {
        screen: Screen::Overview,
        after: Some(RECHECK),
    };
    assert_eq!(session.effects, vec![again.clone(), again]);
    assert!(RECHECK >= Duration::from_millis(500));
    session.effects.clear();
    session.load(Screen::Overview, "home_ready");
    assert!(session.effects.is_empty());
}

fn kind(load: &Load<adperf_client::contract::EnvelopeHomePayload>) -> &'static str {
    match load {
        Load::Loading => "loading",
        Load::Ready(_) => "ready",
        Load::Stale { .. } => "stale",
        Load::Computing(_) => "computing",
        Load::Failed { .. } => "failed",
        Load::Empty(_) => "empty",
        Load::Refused(_) => "refused",
        Load::Broken(_) => "broken",
    }
}

#[test]
fn the_envelope_variants_land_on_their_own_load_states() {
    let mut session = Session::running();
    let cases = [
        ("home_ready", "ready"),
        ("state_computing", "computing"),
        ("state_failed", "failed"),
        ("state_stale", "stale"),
        ("home_no_uploads", "empty"),
    ];
    for (name, want) in cases {
        session.load(Screen::Overview, name);
        assert_eq!(kind(&session.model.overview.load), want, "{name}");
    }
}

#[test]
fn the_cursor_moves_within_the_rows_and_stops_at_both_ends() {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session.keys("k");
    assert_eq!(session.model.overview.cursor, 0);
    session.keys("jj");
    assert_eq!(session.model.overview.cursor, 2);
    session.key(KeyCode::Down);
    session.key(KeyCode::Down);
    assert_eq!(session.model.overview.cursor, 3);
    session.keys("g");
    assert_eq!(session.model.overview.cursor, 0);
    session.keys("G");
    assert_eq!(session.model.overview.cursor, 3);
    session.key(KeyCode::Up);
    assert_eq!(session.model.overview.cursor, 2);
}

#[test]
fn a_shorter_answer_pulls_the_cursor_back_inside_it() {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session.keys("G");
    session.load(Screen::Overview, "home_too_early");
    let rows = session.model.rows(Screen::Overview);
    assert!(session.model.overview.cursor < rows.max(1));
}

#[test]
fn keys_do_nothing_while_the_answer_has_no_rows() {
    let mut session = Session::running();
    session.keys("jG");
    assert_eq!(session.model.overview.cursor, 0);
}

#[test]
fn help_opens_and_closes_and_swallows_other_keys_while_open() {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session.keys("?");
    assert_eq!(session.model.overlay, Some(Overlay::Help));
    session.keys("2j");
    assert_eq!(session.model.screen, Screen::Overview);
    assert_eq!(session.model.overview.cursor, 0);
    session.key(KeyCode::Esc);
    assert_eq!(session.model.overlay, None);
    session.key(KeyCode::F(1));
    session.keys("?");
    assert_eq!(session.model.overlay, None);
}

#[test]
fn q_closes_the_help_first_and_quits_second() {
    let mut session = Session::running();
    session.keys("?q");
    assert!(!session.model.quit);
    assert_eq!(session.model.overlay, None);
    session.keys("q");
    assert!(session.model.quit);
}

#[test]
fn ctrl_c_quits_even_with_help_open() {
    use crossterm::event::{KeyEvent, KeyModifiers};
    let mut session = Session::running();
    session.keys("?");
    session.send(Msg::Key(KeyEvent::new(
        KeyCode::Char('c'),
        KeyModifiers::CONTROL,
    )));
    assert!(session.model.quit);
}

#[test]
fn refresh_reads_the_current_screen_again() {
    let mut session = Session::running();
    session.keys("2");
    session.load(Screen::Brief, "brief_ready");
    session.effects.clear();
    session.key(KeyCode::F(5));
    assert_eq!(session.effects, vec![fetch(Screen::Brief)]);
}

#[test]
fn going_back_to_a_screen_whose_first_read_is_pending_reads_it_once() {
    let mut session = Session::running();
    session.effects.clear();
    session.keys("212");
    assert_eq!(session.effects, vec![fetch(Screen::Brief)]);
}

#[test]
fn refresh_while_an_answer_is_awaited_adds_no_second_read() {
    let mut session = Session::running();
    session.key(KeyCode::F(5));
    session.load(Screen::Overview, "state_computing");
    session.effects.clear();
    session.key(KeyCode::F(5));
    session.load(Screen::Overview, "state_computing");
    assert_eq!(
        session.effects,
        vec![Effect::Fetch {
            screen: Screen::Overview,
            after: Some(RECHECK),
        }]
    );
}

#[test]
fn refresh_on_a_failed_start_tries_to_start_again() {
    let (model, _) = update(
        Model::new(false),
        Msg::Service(ServiceState::Failed(Failure::EngineExited {
            code: Some(1),
            line: "x".into(),
        })),
    );
    let (model, effects) = update(
        model,
        Msg::Key(crossterm::event::KeyEvent::new(
            KeyCode::F(5),
            crossterm::event::KeyModifiers::NONE,
        )),
    );
    assert_eq!(effects, vec![Effect::StartService]);
    assert_eq!(model.service, ServiceState::Starting(Step::Looking));
}

#[test]
fn unbound_keys_change_nothing() {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session.effects.clear();
    session.keys("azxw/");
    assert_eq!(session.model.screen, Screen::Overview);
    assert!(session.effects.is_empty());
    assert!(!session.model.quit);
}
