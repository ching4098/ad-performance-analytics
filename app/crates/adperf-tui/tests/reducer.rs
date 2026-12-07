mod common;

use std::time::Duration;

use adperf_client::startup::{Failure, Step};
use adperf_tui::model::{Effect, Load, Model, Msg, Overlay, Screen, ServiceState};
use adperf_tui::update::{RECHECK, update};
use common::{PORT, Session, line_with};
use crossterm::event::KeyCode;

fn fetch(screen: Screen) -> Effect {
    Effect::Fetch {
        screen,
        key: None,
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
        key: None,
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
            key: None,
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

mod mouse {
    use super::*;
    use adperf_tui::keymap::Action;
    use adperf_tui::layout::arrange;
    use adperf_tui::model::{Hit, Overlay, Panel, Tile};
    use adperf_tui::view::context;
    use crossterm::event::MouseEventKind;
    use ratatui::layout::Rect;

    fn overview() -> Session {
        let mut session = Session::running();
        session.load(Screen::Overview, "home_ready");
        session
    }

    fn narrow(screen: Screen, fixture: &str) -> Session {
        let mut session = Session::running();
        session.send(Msg::Resize(80, 24));
        if screen == Screen::Brief {
            session.keys("2");
        }
        session.load(screen, fixture);
        session
    }

    fn arranged(session: &Session) -> adperf_tui::layout::Arrangement {
        let (width, height) = session.model.size;
        arrange(&session.model, Rect::new(0, 0, width, height)).expect("room")
    }

    fn row_start(session: &Session, name: &str) -> (u16, u16) {
        let index = name[1..].parse::<usize>().expect("campaign number") - 1;
        let rect = arranged(session)
            .rows
            .iter()
            .find(|(i, _)| *i == index)
            .map(|(_, rect)| *rect)
            .expect("row");
        (rect.x + 2, rect.y)
    }

    fn chip(session: &Session, key: &str) -> (u16, u16) {
        let rect = arranged(session)
            .chips
            .iter()
            .rev()
            .find(|(chip, _)| chip.key == key)
            .map(|(_, rect)| *rect)
            .expect("chip");
        (rect.x + 1, rect.y)
    }

    fn panel_at(session: &Session, panel: Panel) -> Rect {
        arranged(session).panel(panel).expect("panel")
    }

    #[test]
    fn resizing_records_the_terminal_size() {
        let mut session = Session::running();
        session.send(Msg::Resize(100, 30));
        assert_eq!(session.model.size, (100, 30));
    }

    #[test]
    fn hovering_a_tab_explains_the_screen_in_the_context_line() {
        let mut session = overview();
        let (x, y) = session.find("2 brief");
        session.mouse(MouseEventKind::Moved, x, y);
        assert_eq!(session.model.hover, Some(Hit::Tab(Screen::Brief)));
        assert!(context(&session.model).contains(Screen::Brief.question()));
        assert!(session.screen(120, 36).contains(Screen::Brief.question()));
    }

    #[test]
    fn hovering_a_row_highlights_it_and_shows_that_rows_engine_sentence() {
        let mut session = overview();
        let (x, y) = row_start(&session, "C3");
        session.mouse(MouseEventKind::Moved, x, y);
        assert_eq!(session.model.hover, Some(Hit::Row(2)));
        assert!(context(&session.model).starts_with("C3, "));
        assert_eq!(session.model.cursor(Screen::Overview), 0);
        let theme = adperf_tui::theme::Theme::teal();
        assert_eq!(session.cell(x, y).bg, theme.hover.bg.expect("hover"));
        assert_ne!(
            session.cell(x, y).bg,
            theme.selection.bg.expect("selection")
        );
    }

    #[test]
    fn hovering_the_table_head_explains_the_track() {
        let mut session = overview();
        let (x, y) = session.find("range (80%)");
        session.mouse(MouseEventKind::Moved, x, y);
        assert_eq!(session.model.hover, Some(Hit::Head));
        assert!(context(&session.model).contains("best estimate"));
    }

    #[test]
    fn hovering_a_chip_says_what_it_does_and_lights_the_chip() {
        let mut session = overview();
        let (x, y) = session.find(" F5 ");
        session.mouse(MouseEventKind::Moved, x + 1, y);
        assert_eq!(session.model.hover, Some(Hit::Chip(Action::Refresh)));
        assert_eq!(context(&session.model), "refresh now");
        let theme = adperf_tui::theme::Theme::teal();
        assert_eq!(session.cell(x + 1, y).bg, theme.chip_hover.bg.expect("lit"));
    }

    #[test]
    fn hovering_empty_space_falls_back_to_the_hint() {
        let mut session = overview();
        let (x, y) = row_start(&session, "C3");
        session.mouse(MouseEventKind::Moved, x, y);
        session.mouse(MouseEventKind::Moved, 0, 0);
        assert_eq!(session.model.hover, None);
        assert!(context(&session.model).contains("click a tile"));
    }

    #[test]
    fn clicking_a_tab_switches_screens_and_reads_the_brief_once() {
        let mut session = overview();
        session.effects.clear();
        let (x, y) = session.find("2 brief");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Brief);
        assert_eq!(session.effects, vec![fetch(Screen::Brief)]);
        let (x, y) = session.find("1 overview");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Overview);
    }

    #[test]
    fn clicking_a_row_selects_it_and_the_wheel_moves_the_focused_list() {
        let mut session = overview();
        let (x, y) = row_start(&session, "C4");
        session.click(x, y);
        assert_eq!(session.model.cursor(Screen::Overview), 3);
        assert_eq!(session.model.focus, Panel::Campaigns);
        session.mouse(MouseEventKind::ScrollUp, 0, 0);
        assert_eq!(session.model.cursor(Screen::Overview), 2);
        session.mouse(MouseEventKind::ScrollDown, 0, 0);
        assert_eq!(session.model.cursor(Screen::Overview), 3);
    }

    #[test]
    fn clicking_a_panel_focuses_it_and_the_wheel_then_leaves_the_list_alone() {
        let mut session = overview();
        let rect = panel_at(&session, Panel::Selected);
        session.click(rect.x + 4, rect.y + 3);
        assert_eq!(session.model.focus, Panel::Selected);
        session.mouse(MouseEventKind::ScrollDown, 0, 0);
        assert_eq!(session.model.cursor(Screen::Overview), 0);
        let (x, y) = row_start(&session, "C2");
        session.click(x, y);
        assert_eq!(session.model.focus, Panel::Campaigns);
        session.mouse(MouseEventKind::ScrollDown, 0, 0);
        assert_eq!(session.model.cursor(Screen::Overview), 2);
    }

    #[test]
    fn switching_screens_hands_the_focus_to_that_screens_list() {
        let mut session = overview();
        let rect = panel_at(&session, Panel::Selected);
        session.click(rect.x + 4, rect.y + 3);
        session.keys("2");
        assert_eq!(session.model.focus, Panel::Today);
        session.keys("1");
        assert_eq!(session.model.focus, Panel::Campaigns);
    }

    #[test]
    fn each_footer_chip_performs_its_action_when_clicked() {
        let mut session = overview();
        session.effects.clear();
        let (x, y) = chip(&session, "j");
        session.click(x, y);
        assert_eq!(session.model.cursor(Screen::Overview), 1);
        let (x, y) = chip(&session, "k");
        session.click(x, y);
        assert_eq!(session.model.cursor(Screen::Overview), 0);
        let (x, y) = chip(&session, "F5");
        session.click(x, y);
        assert_eq!(session.effects, vec![fetch(Screen::Overview)]);
        let (x, y) = chip(&session, "?");
        session.click(x, y);
        assert_eq!(session.model.overlay, Some(Overlay::Help));
        let (x, y) = chip(&session, "Esc");
        session.click(x, y);
        assert_eq!(session.model.overlay, None);
        let (x, y) = chip(&session, "b");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Brief);
        session.keys("1");
        let (x, y) = chip(&session, "q");
        session.click(x, y);
        assert!(session.model.quit);
    }

    #[test]
    fn the_needs_you_chip_opens_the_brief() {
        let mut session = overview();
        let (x, y) = chip(&session, "b");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Brief);
    }

    #[test]
    fn clicking_a_tile_shows_its_explanation_until_a_key_or_another_click() {
        let mut session = overview();
        let (x, y) = session.find("╭ leading");
        session.click(x + 3, y + 1);
        assert_eq!(session.model.note, Some(Tile::Leading));
        assert!(context(&session.model).contains("highest best estimate"));
        assert!(session.screen(120, 36).contains("highest best estimate"));
        let (x, y) = session.find("╭ ⚠ missing data");
        session.click(x + 3, y + 1);
        assert_eq!(session.model.note, Some(Tile::Missing));
        assert!(context(&session.model).contains("could not run yet"));
        session.keys("j");
        assert_eq!(session.model.note, None);
        session.click(x + 3, y + 1);
        let (rx, ry) = row_start(&session, "C1");
        session.click(rx, ry);
        assert_eq!(session.model.note, None);
    }

    #[test]
    fn a_key_press_hands_the_context_line_back_to_the_hint() {
        let mut session = overview();
        let (x, y) = row_start(&session, "C3");
        session.mouse(MouseEventKind::Moved, x, y);
        session.keys("j");
        assert_eq!(session.model.hover, None);
        assert!(context(&session.model).contains("click a tile"));
    }

    #[test]
    fn a_click_on_the_status_or_under_help_does_nothing() {
        let mut session = overview();
        let (x, y) = session.find("live");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Overview);
        session.keys("?");
        let (x, y) = session.find("help: overview");
        session.click(x, y + 2);
        assert_eq!(session.model.cursor(Screen::Overview), 0);
        assert_eq!(session.model.overlay, Some(Overlay::Help));
    }

    fn assert_zones_match_what_is_drawn(session: &Session) {
        let (width, height) = session.model.size;
        let arr = arrange(&session.model, Rect::new(0, 0, width, height)).expect("room");
        let lines = session.lines(width, height);
        let text_at = |rect: Rect| -> String {
            lines[rect.y as usize]
                .chars()
                .skip(rect.x as usize)
                .take(rect.width as usize)
                .collect()
        };
        for (chip, rect) in &arr.chips {
            let drawn = text_at(*rect);
            assert!(
                drawn.contains(chip.key) && drawn.contains(chip.label),
                "chip {chip:?} at {rect:?} draws {drawn:?}"
            );
            assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Chip(chip.action)));
        }
        for (screen, rect) in &arr.tabs {
            let word = match screen.digit() {
                Some(digit) if arr.collapsed && *screen != session.model.screen => {
                    digit.to_string()
                }
                _ => screen.title().to_owned(),
            };
            assert!(text_at(*rect).contains(&word));
            assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Tab(*screen)));
        }
        for (tile, rect) in &arr.tiles {
            let top = text_at(*rect);
            assert!(top.starts_with('╭') && top.ends_with('╮'), "{top:?}");
            assert_eq!(arr.hit(rect.x + 1, rect.y + 1), Some(Hit::Tile(*tile)));
        }
        for (panel, rect) in &arr.panels {
            let top = text_at(*rect);
            assert!(
                top.starts_with('╭') && top.ends_with('╮'),
                "{panel:?} {top:?}"
            );
            let bottom = lines[(rect.bottom() - 1) as usize]
                .chars()
                .skip(rect.x as usize)
                .take(rect.width as usize)
                .collect::<String>();
            assert!(
                bottom.starts_with('╰') && bottom.ends_with('╯'),
                "{panel:?} {bottom:?}"
            );
        }
        for (index, rect) in &arr.rows {
            assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Row(*index)));
            assert!(rect.y > 0 && (rect.bottom() as usize) <= lines.len());
        }
    }

    #[test]
    fn every_click_zone_sits_exactly_where_it_is_drawn_at_both_sizes_on_both_screens() {
        assert_zones_match_what_is_drawn(&overview());
        assert_zones_match_what_is_drawn(&narrow(Screen::Overview, "home_ready"));
        let mut brief = Session::running();
        brief.keys("2");
        brief.load(Screen::Brief, "brief_followups");
        assert_zones_match_what_is_drawn(&brief);
        assert_zones_match_what_is_drawn(&narrow(Screen::Brief, "brief_ready"));
        assert_zones_match_what_is_drawn(&narrow(Screen::Overview, "state_stale"));
    }

    #[test]
    fn clicking_the_second_line_of_a_brief_row_selects_that_row() {
        let mut session = narrow(Screen::Brief, "brief_ready");
        let (x, y) = session.find("For \"C1\"");
        session.click(x, y + 1);
        assert_eq!(session.model.cursor(Screen::Brief), 1);
    }
}

mod motion {
    use super::*;
    use adperf_tui::motion::{GROW_TICKS, PULSE_STEP, PULSE_TICKS, SWEEP_TICKS, TICK};
    use adperf_tui::theme::Theme;

    fn track_cells(session: &Session) -> usize {
        let lines = session.lines(120, 36);
        line_with(&lines, "C1            474")
            .chars()
            .filter(|c| "█─▄●".contains(*c))
            .count()
    }

    fn arrived() -> Session {
        let mut session = Session::running();
        session.load_animating(Screen::Overview, "home_ready");
        session
    }

    #[test]
    fn a_new_answer_grows_its_bars_from_nothing_to_full_over_the_grow_window() {
        let mut session = arrived();
        assert_eq!(track_cells(&session), 0);
        let mut seen = vec![track_cells(&session)];
        for _ in 0..GROW_TICKS {
            session.ticks(1);
            seen.push(track_cells(&session));
        }
        assert!(seen.windows(2).all(|pair| pair[0] <= pair[1]), "{seen:?}");
        assert!(seen[2] > 0 && seen[2] < *seen.last().unwrap(), "{seen:?}");
        let mut settled = Session::running();
        settled.load(Screen::Overview, "home_ready");
        assert_eq!(*seen.last().unwrap(), track_cells(&settled));
        assert_eq!(settled.model.grow(Screen::Overview), 1.0);
    }

    #[test]
    fn the_grow_window_is_about_300_ms() {
        let span = TICK.as_millis() * u128::from(GROW_TICKS);
        assert!((250..=350).contains(&span), "{span}");
    }

    #[test]
    fn a_stale_answer_polled_again_does_not_replay_the_growth() {
        let mut session = Session::running();
        session.load(Screen::Overview, "state_stale");
        assert_eq!(session.model.grow(Screen::Overview), 1.0);
        session.load_animating(Screen::Overview, "state_stale");
        assert_eq!(session.model.grow(Screen::Overview), 1.0);
        session.load_animating(Screen::Overview, "home_ready");
        assert!(session.model.grow(Screen::Overview) < 1.0);
    }

    #[test]
    fn switching_tabs_runs_a_brief_sweep_that_ends_by_itself() {
        let mut session = Session::running();
        session.load(Screen::Overview, "home_ready");
        assert_eq!(session.model.sweep(), None);
        session.keys("2");
        assert_eq!(session.model.sweep(), Some(0.0));
        session.ticks(SWEEP_TICKS / 2);
        let middle = session.model.sweep().expect("mid-sweep");
        assert!(middle > 0.0 && middle < 1.0);
        session.ticks(SWEEP_TICKS);
        assert_eq!(session.model.sweep(), None);
        session.keys("2");
        assert_eq!(session.model.sweep(), None);
    }

    #[test]
    fn the_sweep_lights_a_panel_edge_while_it_runs() {
        let mut session = Session::running();
        session.load(Screen::Overview, "home_ready");
        let before = session.buffer();
        session.keys("2");
        session.load_animating(Screen::Brief, "brief_ready");
        session.ticks(3);
        let accent = Theme::teal().accent.fg.expect("accent");
        let buffer = session.buffer();
        let lit = (0..120u16).any(|x| {
            let cell = &buffer[(x, 3)];
            cell.symbol() == "─" && cell.fg == accent && before[(x, 3)].fg != accent
        });
        assert!(lit);
    }

    #[test]
    fn the_spinner_turns_while_starting_loading_and_computing() {
        let mut session = Session {
            model: Model::new(false),
            effects: Vec::new(),
        };
        session.send(Msg::Service(ServiceState::Starting(Step::Looking)));
        let frame = |session: &Session| session.screen(80, 24);
        let first = frame(&session);
        session.ticks(2);
        assert_ne!(first, frame(&session));

        let mut loading = Session::running();
        let first = loading.screen(80, 24);
        loading.ticks(2);
        assert_ne!(first, loading.screen(80, 24));

        let mut computing = Session::running();
        computing.load_animating(Screen::Overview, "state_computing");
        let first = computing.screen(80, 24);
        computing.ticks(2);
        assert_ne!(first, computing.screen(80, 24));
    }

    #[test]
    fn the_live_dot_pulses_between_the_accent_and_its_dim_shade() {
        let mut session = Session::running();
        session.load(Screen::Overview, "home_ready");
        let theme = Theme::teal();
        let (x, y) = session.find("●");
        session.model.tick = 0;
        let dim = session.cell(x, y).fg;
        session.model.tick = PULSE_TICKS / 2;
        let bright = session.cell(x, y).fg;
        assert_eq!(dim, theme.accent_dim.fg.expect("dim"));
        assert_eq!(bright, theme.accent.fg.expect("accent"));
    }

    #[test]
    fn reduced_motion_shows_the_settled_frame_at_once_and_asks_for_no_ticks() {
        let mut session = Session::running();
        session.model.motion.on = false;
        session.load_animating(Screen::Overview, "home_ready");
        assert_eq!(session.model.grow(Screen::Overview), 1.0);
        assert!(track_cells(&session) > 30);
        session.keys("2");
        assert_eq!(session.model.sweep(), None);
        assert_eq!(session.model.cadence(), None);
        let mut starting = Session {
            model: Model::new(false),
            effects: Vec::new(),
        };
        starting.model.motion.on = false;
        starting.send(Msg::Service(ServiceState::Starting(Step::Looking)));
        assert_eq!(starting.model.cadence(), None);
        let first = starting.screen(80, 24);
        starting.ticks(5);
        assert_eq!(first, starting.screen(80, 24));
        assert!(first.contains('…'));
    }

    #[test]
    fn redraws_are_asked_for_only_while_something_moves() {
        let mut session = Session::running();
        assert_eq!(session.model.cadence(), Some(TICK));
        session.load_animating(Screen::Overview, "home_ready");
        assert_eq!(session.model.cadence(), Some(TICK));
        session.settle();
        assert_eq!(session.model.cadence(), Some(PULSE_STEP));
        session.load_animating(Screen::Overview, "state_computing");
        assert_eq!(session.model.cadence(), Some(TICK));
        session.send(Msg::Service(ServiceState::Failed(Failure::TimedOut {
            waited_secs: 1,
            line: String::new(),
        })));
        session.settle();
        assert_eq!(session.model.cadence(), None);
    }

    #[test]
    fn stepping_the_same_ticks_always_gives_the_same_frame() {
        let run = || {
            let mut session = Session::running();
            session.load_animating(Screen::Overview, "home_ready");
            session.ticks(4);
            session.screen(120, 36)
        };
        assert_eq!(run(), run());
    }
}
