mod common;

use adperf_tui::keymap::Action;
use adperf_tui::layout::arrange;
use adperf_tui::model::{Effect, Hit, Load, Msg, Screen};
use adperf_tui::update::RECHECK;
use common::{Session, line_with};
use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
use ratatui::layout::Rect;

fn overview() -> Session {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session.effects.clear();
    session
}

fn fetches(session: &Session) -> Vec<(Screen, Option<String>)> {
    session
        .effects
        .iter()
        .filter_map(|effect| match effect {
            Effect::Fetch {
                screen,
                key,
                after: None,
            } => Some((*screen, key.clone())),
            _ => None,
        })
        .collect()
}

fn campaign() -> Session {
    let mut session = overview();
    session.key(KeyCode::Enter);
    session.load(Screen::Campaign, "campaign_early");
    session.effects.clear();
    session
}

#[test]
fn enter_on_an_overview_row_opens_the_campaign_of_that_row_and_asks_for_it() {
    let mut session = overview();
    session.key(KeyCode::Enter);
    assert_eq!(session.model.screen, Screen::Campaign);
    let drill = session.model.drill.clone().expect("a campaign is open");
    assert_eq!((drill.key.as_str(), drill.name.as_str()), ("c1", "C1"));
    assert_eq!(drill.back, Screen::Overview);
    assert_eq!(fetches(&session), [(Screen::Campaign, Some("c1".into()))]);
}

#[test]
fn enter_opens_the_row_under_the_cursor() {
    let mut session = overview();
    session.key(KeyCode::Down);
    session.key(KeyCode::Down);
    let expected = session
        .model
        .overview
        .load
        .answer()
        .expect("home")
        .data
        .campaigns[2]
        .subject
        .key
        .clone();
    session.key(KeyCode::Enter);
    assert_eq!(session.model.drill.as_ref().expect("open").key, expected);
    assert_eq!(fetches(&session), [(Screen::Campaign, Some(expected))]);
}

#[test]
fn esc_and_backspace_go_back_to_where_the_campaign_was_opened_from() {
    for back in [KeyCode::Esc, KeyCode::Backspace] {
        let mut session = campaign();
        session.key(back);
        assert_eq!(session.model.screen, Screen::Overview);
        assert!(session.model.drill.is_none());
        assert_eq!(session.model.focus, Screen::Overview.list());
    }
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session.keys("3");
    session.load(Screen::Changes, "changes_shift");
    session.key(KeyCode::Enter);
    session.key(KeyCode::Esc);
    assert_eq!(session.model.screen, Screen::Changes);
}

#[test]
fn esc_does_nothing_on_a_screen_that_is_not_a_drill_down() {
    let mut session = overview();
    session.key(KeyCode::Esc);
    assert_eq!(session.model.screen, Screen::Overview);
    assert!(!session.model.quit);
    session.keys("2");
    session.key(KeyCode::Esc);
    assert_eq!(session.model.screen, Screen::Brief);
}

#[test]
fn tab_switches_between_days_and_segments_and_asks_for_segments_once() {
    let mut session = campaign();
    session.key(KeyCode::Tab);
    assert_eq!(session.model.screen, Screen::Segments);
    assert_eq!(fetches(&session), [(Screen::Segments, Some("c1".into()))]);
    session.load(Screen::Segments, "segments_clear");
    session.effects.clear();
    session.send(Msg::Key(KeyEvent::new(
        KeyCode::BackTab,
        KeyModifiers::SHIFT,
    )));
    assert_eq!(session.model.screen, Screen::Campaign);
    session.key(KeyCode::Tab);
    assert_eq!(session.model.screen, Screen::Segments);
    assert!(fetches(&session).is_empty());
}

#[test]
fn tab_does_nothing_where_there_is_no_campaign_to_switch_in() {
    let mut session = overview();
    session.key(KeyCode::Tab);
    assert_eq!(session.model.screen, Screen::Overview);
}

#[test]
fn digits_one_to_five_reach_the_tabs_and_six_is_left_alone() {
    let mut session = overview();
    session.keys("3");
    assert_eq!(session.model.screen, Screen::Changes);
    assert_eq!(fetches(&session), [(Screen::Changes, None)]);
    session.keys("2");
    assert_eq!(session.model.screen, Screen::Brief);
    session.keys("1");
    assert_eq!(session.model.screen, Screen::Overview);
    session.keys("4");
    assert_eq!(session.model.screen, Screen::Record);
    assert_eq!(fetches(&session).last(), Some(&(Screen::Record, None)));
    session.keys("5");
    assert_eq!(session.model.screen, Screen::Data);
    assert_eq!(fetches(&session).last(), Some(&(Screen::Data, None)));
    session.keys("6");
    assert_eq!(session.model.screen, Screen::Data);
}

#[test]
fn enter_on_a_change_opens_that_campaign() {
    let mut session = Session::running();
    session.keys("3");
    session.load(Screen::Changes, "changes_shift");
    session.effects.clear();
    session.key(KeyCode::Down);
    session.key(KeyCode::Enter);
    assert_eq!(session.model.screen, Screen::Campaign);
    assert_eq!(session.model.drill.as_ref().expect("open").key, "c2");
    assert_eq!(session.model.drill.expect("open").back, Screen::Changes);
}

#[test]
fn the_cursor_stays_inside_each_new_list() {
    let mut session = Session::running();
    session.keys("3");
    session.load(Screen::Changes, "changes_shift");
    let count = session.model.rows(Screen::Changes);
    assert_eq!(count, 4);
    session.keys("G");
    assert_eq!(session.model.cursor(Screen::Changes), count - 1);
    session.keys("jjj");
    assert_eq!(session.model.cursor(Screen::Changes), count - 1);
    session.keys("g");
    session.keys("kk");
    assert_eq!(session.model.cursor(Screen::Changes), 0);
}

#[test]
fn horizon_keys_cycle_the_tabs_and_reset_the_day_cursor() {
    let mut session = campaign();
    session.keys("jj");
    assert_eq!(session.model.cursor(Screen::Campaign), 2);
    assert_eq!(session.model.horizon(), 0);
    session.keys("l");
    assert_eq!(session.model.horizon(), 1);
    assert_eq!(session.model.cursor(Screen::Campaign), 0);
    assert_eq!(session.model.rows(Screen::Campaign), 0);
    session.keys("]");
    assert_eq!(session.model.horizon(), 0);
    session.keys("[");
    assert_eq!(session.model.horizon(), 1);
    session.keys("h");
    assert_eq!(session.model.horizon(), 0);
    assert_eq!(session.model.rows(Screen::Campaign), 7);
}

#[test]
fn h_and_l_do_nothing_off_the_campaign_and_r_is_unbound() {
    let mut session = overview();
    session.keys("hlr[]");
    assert_eq!(session.model.screen, Screen::Overview);
    assert!(session.effects.is_empty());
    let mut session = campaign();
    session.keys("r");
    assert_eq!(session.model.horizon(), 0);
    assert!(session.effects.is_empty());
}

#[test]
fn an_answer_for_a_campaign_that_is_no_longer_open_is_dropped() {
    let mut session = overview();
    session.key(KeyCode::Enter);
    session.key(KeyCode::Esc);
    session.key(KeyCode::Down);
    session.key(KeyCode::Enter);
    assert_eq!(session.model.drill.as_ref().expect("open").key, "c2");
    session.send(Msg::Answer(Box::new(common::answer(
        Screen::Campaign,
        "campaign_early",
        "c1",
    ))));
    assert!(session.model.campaign.load.is_loading());
    session.send(Msg::Answer(Box::new(common::answer(
        Screen::Campaign,
        "campaign_early",
        "c2",
    ))));
    assert!(session.model.campaign.load.answer().is_some());
}

#[test]
fn opening_the_campaign_that_is_already_open_keeps_it_and_another_one_starts_fresh() {
    let mut session = campaign();
    session.keys("l");
    session.keys("1");
    session.key(KeyCode::Enter);
    assert!(session.model.campaign.load.answer().is_some());
    assert_eq!(session.model.horizon(), 1);
    assert!(fetches(&session).is_empty());
    session.keys("1");
    session.key(KeyCode::Down);
    session.key(KeyCode::Enter);
    assert!(session.model.campaign.load.is_loading());
    assert_eq!(session.model.horizon(), 0);
    assert_eq!(fetches(&session), [(Screen::Campaign, Some("c2".into()))]);
}

#[test]
fn closing_a_campaign_and_opening_it_again_asks_for_it_again() {
    let mut session = campaign();
    session.key(KeyCode::Esc);
    session.key(KeyCode::Enter);
    assert!(session.model.campaign.load.is_loading());
    assert_eq!(fetches(&session), [(Screen::Campaign, Some("c1".into()))]);
}

#[test]
fn a_computing_or_stale_campaign_is_read_again_with_its_key() {
    let mut session = overview();
    session.key(KeyCode::Enter);
    session.effects.clear();
    session.load(Screen::Campaign, "state_computing");
    session.load(Screen::Campaign, "state_stale_campaign");
    let again = Effect::Fetch {
        screen: Screen::Campaign,
        key: Some("c1".into()),
        after: Some(RECHECK),
    };
    assert_eq!(session.effects, vec![again.clone(), again]);
    assert!(matches!(session.model.campaign.load, Load::Stale { .. }));
}

#[test]
fn refresh_reads_the_screen_that_is_open_with_its_key() {
    let mut session = campaign();
    session.key(KeyCode::F(5));
    assert_eq!(fetches(&session), [(Screen::Campaign, Some("c1".into()))]);
    session.effects.clear();
    session.key(KeyCode::Tab);
    session.load(Screen::Segments, "segments_clear");
    session.effects.clear();
    session.key(KeyCode::F(5));
    assert_eq!(fetches(&session), [(Screen::Segments, Some("c1".into()))]);
}

#[test]
fn the_header_gains_a_pill_for_the_open_campaign_that_goes_back_to_it() {
    let mut session = campaign();
    let text = session.lines(120, 36);
    assert!(line_with(&text, "adperf").contains("5 data   campaign"));
    session.keys("1");
    assert_eq!(session.model.screen, Screen::Overview);
    let (x, y) = session.find("campaign");
    session.click(x, y);
    assert_eq!(session.model.screen, Screen::Campaign);
    session.key(KeyCode::Tab);
    assert!(line_with(&session.lines(120, 36), "adperf").contains("5 data   segments"));
}

mod click_map {
    use super::*;
    use crossterm::event::MouseEventKind;

    #[test]
    fn clicking_the_changes_tab_goes_there() {
        let mut session = overview();
        let (x, y) = session.find("3 changes");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Changes);
        assert_eq!(fetches(&session), [(Screen::Changes, None)]);
    }

    #[test]
    fn a_click_selects_a_row_and_a_second_click_on_it_opens_the_campaign() {
        let mut session = overview();
        let (x, y) = session.find("C2");
        session.click(x, y);
        assert_eq!(session.model.cursor(Screen::Overview), 1);
        assert_eq!(session.model.screen, Screen::Overview);
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Campaign);
        assert_eq!(session.model.drill.expect("open").key, "c2");
    }

    #[test]
    fn a_click_in_the_changes_list_selects_and_a_second_opens() {
        let mut session = Session::running();
        session.keys("3");
        session.load(Screen::Changes, "changes_shift");
        let (x, y) = session.find("C3");
        session.click(x, y);
        assert_eq!(session.model.cursor(Screen::Changes), 2);
        session.click(x, y);
        assert_eq!(session.model.drill.expect("open").key, "c3");
    }

    #[test]
    fn the_strip_tabs_and_horizon_tabs_answer_clicks() {
        let mut session = campaign();
        let (x, y) = session.find("by day 30");
        session.click(x, y);
        assert_eq!(session.model.horizon(), 1);
        let (x, y) = session.find("segments");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Segments);
        assert_eq!(fetches(&session), [(Screen::Segments, Some("c1".into()))]);
    }

    #[test]
    fn hovering_a_horizon_or_a_strip_tab_lights_it_and_a_chip_describes_itself() {
        let mut session = campaign();
        let (x, y) = session.find("by day 30");
        session.mouse(MouseEventKind::Moved, x, y);
        assert_eq!(session.model.hover, Some(Hit::Horizon(1)));
        let (x, y) = session.find("Tab  segments");
        session.mouse(MouseEventKind::Moved, x, y);
        assert_eq!(
            session.model.hover,
            Some(Hit::Chip(Action::Go(Screen::Segments)))
        );
        assert!(
            session
                .lines(120, 36)
                .iter()
                .any(|line| line.contains("show the segments tab"))
        );
    }

    #[test]
    fn the_wheel_moves_the_selection_of_each_new_list() {
        let mut session = campaign();
        session.mouse(MouseEventKind::ScrollDown, 10, 15);
        assert_eq!(session.model.cursor(Screen::Campaign), 1);
        session.mouse(MouseEventKind::ScrollUp, 10, 15);
        assert_eq!(session.model.cursor(Screen::Campaign), 0);
    }

    #[test]
    fn every_zone_the_new_screens_draw_is_the_zone_that_answers_a_click() {
        let mut session = campaign();
        for (width, height) in [(80u16, 24u16), (120, 36)] {
            session.send(Msg::Resize(width, height));
            for screen in [Screen::Campaign, Screen::Segments, Screen::Changes] {
                match screen {
                    Screen::Campaign => {
                        session.model.screen = Screen::Campaign;
                    }
                    Screen::Segments => {
                        session.model.screen = Screen::Segments;
                        session.load(Screen::Segments, "segments_clear");
                    }
                    _ => {
                        session.model.screen = Screen::Changes;
                        session.load(Screen::Changes, "changes_shift");
                    }
                }
                let arr = arrange(&session.model, Rect::new(0, 0, width, height)).expect("room");
                let lines = session.lines(width, height);
                let at = |rect: Rect| -> String {
                    lines[rect.y as usize]
                        .chars()
                        .skip(rect.x as usize)
                        .take(rect.width as usize)
                        .collect()
                };
                for (chip, rect) in &arr.chips {
                    assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Chip(chip.action)));
                    assert!(at(*rect).contains(chip.key), "{chip:?} {screen:?}");
                }
                for (target, rect) in &arr.tabs {
                    assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Tab(*target)));
                    let word = match target.digit() {
                        Some(digit) if arr.collapsed && *target != session.model.screen => {
                            digit.to_string()
                        }
                        _ => target.title().to_owned(),
                    };
                    assert!(at(*rect).contains(&word), "{word:?} in {:?}", at(*rect));
                }
                for (target, rect) in &arr.sections {
                    assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Section(*target)));
                    assert!(at(*rect).contains(target.title()) || at(*rect).contains("days"));
                }
                for (index, rect) in &arr.horizons {
                    assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Horizon(*index)));
                    assert!(at(*rect).contains("by day"), "{:?}", at(*rect));
                }
                for (index, rect) in &arr.rows {
                    assert_eq!(arr.hit(rect.x, rect.y), Some(Hit::Row(*index)));
                }
                for (_, rect) in &arr.panels {
                    assert!(at(*rect).starts_with('╭') && at(*rect).ends_with('╮'));
                }
            }
        }
    }
}
