mod common;

use adperf_tui::model::{Msg, Screen};
use adperf_tui::theme::Theme;
use common::{Session, line_with};
use crossterm::event::KeyCode;
use ratatui::style::{Color, Modifier};

fn at(width: u16, height: u16, screen: Screen, fixture: &str) -> Session {
    let mut session = Session::running();
    session.send(Msg::Resize(width, height));
    session.show(screen, fixture);
    session
}

fn squeezed(session: &Session) -> String {
    let (width, height) = session.model.size;
    session
        .screen(width, height)
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

fn words(session: &Session) -> String {
    squeezed(session)
        .chars()
        .map(|c| {
            if "│╭╮╰╯─".contains(c) {
                ' '
            } else {
                c
            }
        })
        .collect::<String>()
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

const NARROW: (u16, u16) = (80, 24);
const WIDE: (u16, u16) = (120, 36);

mod changes {
    use super::*;

    #[test]
    fn the_summary_ends_its_opening_clause_before_the_next_sentence() {
        let session = at(120, 36, Screen::Changes, "changes_shift");
        let text = words(&session);
        assert!(text.contains("after delivery. All campaigns:"), "{text}");
    }

    #[test]
    fn at_80_by_24_the_summary_the_moves_and_the_selected_change_are_stacked() {
        let session = at(80, 24, Screen::Changes, "changes_shift");
        let lines = session.lines(80, 24);
        assert!(line_with(&lines, "adperf").contains("3 changes"));
        let text = words(&session);
        assert!(squeezed(&session).contains("╭ summary"));
        assert!(
            text.contains("All campaigns: 2,071 against 2,228 (-7%), 556 of them still to arrive.")
        );
        assert!(text.contains("1 real shift(s), 0 too early to tell, 3 within normal variation."));
        assert!(text.contains("call campaign now before change"));
        assert!(text.contains("▌ shift C1 498 633 -21%"));
        assert!(text.contains("steady C2 626 636 -2%"));
        assert!(text.contains("steady C4 391 395 -1%"));
        assert!(squeezed(&session).contains("╭ C1"));
        assert!(text.contains("call shift"));
        assert!(text.contains("now, before 498 against 633 -21%"));
        assert!(text.contains("4 compared"));
    }

    #[test]
    fn at_120_by_36_four_tiles_carry_the_payload_totals() {
        let session = at(120, 36, Screen::Changes, "changes_shift");
        let lines = session.lines(120, 36);
        let titles = line_with(&lines, "this window");
        for title in ["this window", "before", "still to arrive", "real shifts"] {
            assert!(titles.contains(title), "{title}");
        }
        let values = line_with(&lines, "2,071");
        for value in ["2,228", "556", "1 of 4"] {
            assert!(values.contains(value), "{value}");
        }
        let subs = line_with(&lines, "not counted yet");
        for sub in [
            "2026-01-22 to 2026-01-28",
            "2026-01-15 to 2026-01-21",
            "beyond normal variation",
        ] {
            assert!(subs.contains(sub), "{sub}");
        }
        let text = squeezed(&session);
        assert!(text.contains("where it came from"));
        assert!(text.contains("By device, it came mostly from device mobile: 420"));
        assert!(text.contains("80% range 482 to 515"));
        assert!(text.contains("seen so far 341"));
        assert!(text.contains("noise relative range 10%, z -4.0"));
    }

    #[test]
    fn moving_the_cursor_swaps_the_detail_and_a_steady_campaign_is_not_called_a_shift() {
        let mut session = at(120, 36, Screen::Changes, "changes_shift");
        session.key(KeyCode::Down);
        let text = squeezed(&session);
        assert!(text.contains("▌ steady C2"));
        assert!(text.contains("╭ C2"));
        assert!(text.contains("call steady"));
        assert!(!text.contains("call shift"));
    }

    #[test]
    fn a_campaign_that_is_too_early_to_call_says_when_to_check_again() {
        let session = at(120, 36, Screen::Changes, "changes_too_early");
        let text = squeezed(&session);
        assert!(text.contains("too early"));
        assert!(text.contains("check on 2026-01-07"));
        let lines = session.lines(120, 36);
        assert!(line_with(&lines, "of 4").contains("0 of 4"));
    }

    #[test]
    fn no_row_calls_a_change_good_or_bad() {
        let session = at(120, 36, Screen::Changes, "changes_shift");
        let text = squeezed(&session).to_lowercase();
        assert!(!text.contains(" good "));
        assert!(!text.contains(" bad "));
    }
}

mod campaign {
    use super::*;

    #[test]
    fn at_80_by_24_the_strip_headline_days_and_selected_day_are_there() {
        let session = at(80, 24, Screen::Campaign, "campaign_early");
        let lines = session.lines(80, 24);
        let strip = line_with(&lines, "segments");
        assert!(strip.contains("C1") && strip.contains("days"));
        assert!(strip.contains("by day 7") && strip.contains("by day 30"));
        let header = line_with(&lines, "adperf");
        assert!(header.contains(" 3 ") && header.contains(" 5 ") && header.contains("campaign"));
        assert!(header.contains("live"));
        let text = squeezed(&session);
        assert!(text.contains("C1, 03 Jan to 09 Jan: about 637 conversions by day 7"));
        assert!(text.contains("Conversions by day 7 after delivery (early forecast)"));
        assert!(text.contains("7 days"));
        assert!(text.contains("day so far range (80%) conv."));
        assert!(text.contains("▌ 2026-01-03 87"));
        assert!(text.contains("2026-01-09 37"));
        assert!(text.contains("╭ day 2026-01-03"));
        assert!(text.contains("best estimate 92 ▲ +5 to come"));
        assert!(text.contains("settles 2026-01-10"));
        assert!(text.contains("immature, uncalibrated"));
        let footer = lines.last().expect("footer");
        assert!(footer.contains("Tab  segments") && footer.contains("h/l  horizon"));
        assert!(footer.contains("Esc  back"));
    }

    #[test]
    fn at_120_by_36_the_tiles_carry_the_campaign_figures() {
        let session = at(120, 36, Screen::Campaign, "campaign_early");
        let lines = session.lines(120, 36);
        let values = line_with(&lines, "10.99");
        for value in ["474", "637", "585 to 694"] {
            assert!(values.contains(value), "{value}");
        }
        let subs = line_with(&lines, "counted up to now");
        for sub in [
            "settles 2026-01-16",
            "where it should land",
            "vs 14.77 so far",
        ] {
            assert!(subs.contains(sub), "{sub}");
        }
        let titles = line_with(&lines, "best estimate");
        assert!(titles.contains("so far") && titles.contains("cost/conv."));
    }

    #[test]
    fn moving_down_the_days_swaps_the_detail_panel() {
        let mut session = at(80, 24, Screen::Campaign, "campaign_early");
        session.keys("jj");
        let text = squeezed(&session);
        assert!(text.contains("▌ 2026-01-05 75"));
        assert!(text.contains("╭ day 2026-01-05"));
        assert!(!text.contains("╭ day 2026-01-03"));
    }

    #[test]
    fn the_unavailable_horizon_says_what_it_needs_and_never_prints_a_command() {
        let mut session = at(80, 24, Screen::Campaign, "campaign_early");
        session.keys("l");
        let text = squeezed(&session);
        assert!(text.contains("by day 30 is not available"));
        assert!(text.contains("Conversions by day 30 after delivery (30-day forecast)"));
        assert!(
            text.contains("Needs the same dates uploaded again 30 or more days after delivery")
        );
        assert!(text.contains("what it needs"));
        assert!(text.contains("Upload the same dates again on or after 2026-02-08"));
        assert!(!text.contains("adperf ingest"));
        assert!(!text.contains("▌ 2026"));
    }

    #[test]
    fn both_horizons_are_labelled_and_the_active_one_is_the_pill() {
        let mut session = at(80, 24, Screen::Campaign, "campaign_early");
        let (x, y) = session.find("by day 7");
        assert!(session.cell(x + 1, y).bg != Color::Reset);
        let (x30, y30) = session.find("by day 30");
        assert_ne!(session.cell(x30 + 1, y30).bg, session.cell(x + 1, y).bg);
        session.keys("l");
        let (x30, y30) = session.find("by day 30");
        assert!(session.cell(x30 + 1, y30).bg != Color::Reset);
    }
}

mod segments {
    use super::*;

    #[test]
    fn at_80_by_24_the_ranking_shows_range_bars_and_the_lead() {
        let session = at(80, 24, Screen::Segments, "segments_clear");
        let text = squeezed(&session);
        assert!(text.contains("segments"));
        assert!(text.contains("╭ ranking"));
        assert!(text.contains("2 ranked"));
        assert!(text.contains("# segment metric range (80%) value"));
        assert!(text.contains("▌ 1 device = mobile ctr"));
        assert!(text.contains("5.00%"));
        assert!(text.contains("2 device = desktop ctr"));
        assert!(text.contains("3.33%"));
        assert!(text.contains("▄●▄"));
        assert!(text.contains("╭ device = mobile"));
        assert!(text.contains("For C1, device mobile ranks 1 on click rate: 5.00%"));
        assert!(text.contains("rank 1 of 2 by ctr"));
        assert!(text.contains("lead clear pending"));
        assert!(text.contains("⚠ missing data (1)"));
        assert!(text.contains("Segments are ranked by click rate instead"));
    }

    #[test]
    fn each_way_the_lead_can_be_unclear_shows_the_engines_sentence() {
        for fixture in ["segments_too_close", "segments_thin", "segments_alone"] {
            let session = at(120, 36, Screen::Segments, fixture);
            let text = squeezed(&session);
            assert!(text.contains("lead unclear"), "{fixture}\n{text}");
            assert!(!text.contains("lead clear"), "{fixture}");
        }
        let too_close = squeezed(&at(120, 36, Screen::Segments, "segments_too_close"));
        assert!(too_close.contains("close to call on click rate (5.01% vs 4.99%)"));
    }

    #[test]
    fn moving_to_the_second_segment_swaps_the_detail() {
        let mut session = at(120, 36, Screen::Segments, "segments_clear");
        session.key(KeyCode::Down);
        let text = squeezed(&session);
        assert!(text.contains("▌ 2 device = desktop"));
        assert!(text.contains("╭ device = desktop"));
        assert!(text.contains("rank 2 of 2 by ctr"));
    }

    #[test]
    fn a_rate_is_a_percentage_and_never_a_raw_fraction() {
        let session = at(120, 36, Screen::Segments, "segments_clear");
        let text = squeezed(&session);
        assert!(!text.contains("0.0499"));
        assert!(text.contains("80% range 4.99% to 5.01%"));
    }

    #[test]
    fn the_tab_key_shows_the_same_campaign_on_the_other_tab() {
        let mut session = at(120, 36, Screen::Segments, "segments_clear");
        let lines = session.lines(120, 36);
        assert!(line_with(&lines, "adperf").contains("segments"));
        assert!(line_with(&lines, "C1   days").contains("segments"));
        session.key(KeyCode::Tab);
        assert_eq!(session.model.screen, Screen::Campaign);
        assert!(line_with(&session.lines(120, 36), "adperf").contains("campaign"));
    }
}

mod states {
    use super::*;

    const SCREENS: [(Screen, &str); 3] = [
        (Screen::Changes, "changes_shift"),
        (Screen::Campaign, "campaign_early"),
        (Screen::Segments, "segments_clear"),
    ];

    fn stale(screen: Screen) -> &'static str {
        match screen {
            Screen::Changes => "state_stale_changes",
            Screen::Campaign => "state_stale_campaign",
            _ => "state_stale_segments",
        }
    }

    #[test]
    fn computing_shows_the_jobs_sentence_and_no_numbers_on_every_screen() {
        for (screen, _) in SCREENS {
            for (width, height) in [NARROW, WIDE] {
                let session = at(width, height, screen, "state_computing");
                let text = squeezed(&session);
                assert!(text.contains("working on it"), "{screen:?}");
                assert!(text.contains("Updating the answer."), "{screen:?}");
                assert!(!text.contains("range (80%)"), "{screen:?}");
                assert!(!text.contains("so far"), "{screen:?}");
                assert!(!text.contains("▌"), "{screen:?}");
            }
        }
    }

    #[test]
    fn failed_shows_the_engines_sentence_and_what_to_do_on_every_screen() {
        for (screen, _) in SCREENS {
            let session = at(80, 24, screen, "state_failed");
            let text = squeezed(&session);
            assert!(text.contains("something went wrong"), "{screen:?}");
            assert!(text.contains("The recompute did not finish."), "{screen:?}");
            assert!(
                text.contains("Upload again, or restart the service."),
                "{screen:?}"
            );
        }
    }

    #[test]
    fn stale_keeps_the_panels_under_a_banner_on_every_screen() {
        for (screen, fresh) in SCREENS {
            for (width, height) in [NARROW, WIDE] {
                let fresh_text = squeezed(&at(width, height, screen, fresh));
                let session = at(width, height, screen, stale(screen));
                let text = squeezed(&session);
                assert!(
                    text.contains("These numbers are from before the latest change."),
                    "{screen:?}"
                );
                assert!(text.contains("Waiting to update the answer."), "{screen:?}");
                assert!(!fresh_text.contains("These numbers are from before"));
                let marker = match screen {
                    Screen::Changes => "▌ shift C1 498",
                    Screen::Campaign => "▌ 2026-01-03 87",
                    _ => "▌ 1 device = mobile",
                };
                assert!(text.contains(marker), "{screen:?} {text}");
            }
        }
    }

    #[test]
    fn empty_says_what_is_missing_and_its_next_step_on_every_screen() {
        for (screen, _) in SCREENS {
            let session = at(80, 24, screen, "home_no_uploads");
            let text = squeezed(&session);
            assert!(text.contains("nothing uploaded yet"), "{screen:?}");
            assert!(text.contains("next step"), "{screen:?}");
        }
    }

    #[test]
    fn loading_says_so_and_never_shows_a_zero() {
        let mut session = Session::running();
        session.keys("3");
        let text = squeezed(&session);
        assert!(text.contains("loading"));
        assert!(!text.contains("0 of"));
    }
}

mod looks {
    use super::*;

    const CASES: [(Screen, &str); 6] = [
        (Screen::Changes, "changes_shift"),
        (Screen::Changes, "changes_too_early"),
        (Screen::Campaign, "campaign_early"),
        (Screen::Segments, "segments_clear"),
        (Screen::Segments, "segments_too_close"),
        (Screen::Segments, "segments_alone"),
    ];

    #[test]
    fn ascii_mode_draws_only_ascii_on_every_new_screen_at_both_sizes() {
        for (screen, fixture) in CASES {
            for (width, height) in [NARROW, WIDE] {
                let mut session = Session::running();
                session.send(Msg::Resize(width, height));
                session.model.ascii = true;
                session.model.motion.on = false;
                session.show(screen, fixture);
                let text = session.screen(width, height);
                assert!(text.is_ascii(), "{fixture} {width}x{height}:\n{text}");
            }
        }
    }

    #[test]
    fn ascii_mode_draws_only_ascii_in_the_unavailable_horizon_and_the_states() {
        for (screen, fixture) in [
            (Screen::Campaign, "state_computing"),
            (Screen::Changes, "state_failed"),
            (Screen::Segments, "state_stale_segments"),
        ] {
            let mut session = Session::running();
            session.model.ascii = true;
            session.model.motion.on = false;
            session.show(screen, fixture);
            assert!(session.screen(80, 24).is_ascii(), "{fixture}");
        }
        let mut session = Session::running();
        session.model.ascii = true;
        session.show(Screen::Campaign, "campaign_early");
        session.keys("l");
        assert!(session.screen(120, 36).is_ascii());
    }

    #[test]
    fn without_colour_every_new_screen_has_no_colour_and_the_same_layout_as_teal() {
        for (screen, fixture) in CASES {
            for (width, height) in [NARROW, WIDE] {
                let render = |theme: Theme| {
                    let mut session = Session::running();
                    session.send(Msg::Resize(width, height));
                    session.model.theme = theme;
                    session.model.motion.on = false;
                    session.show(screen, fixture);
                    session
                };
                let plain = render(Theme::plain());
                let buffer = plain.buffer();
                for y in 0..height {
                    for x in 0..width {
                        let cell = buffer[(x, y)].clone();
                        assert_eq!(cell.fg, Color::Reset, "{fixture} fg at {x},{y}");
                        assert_eq!(cell.bg, Color::Reset, "{fixture} bg at {x},{y}");
                    }
                }
                let (x, y) = plain.find("▌");
                assert!(
                    plain.cell(x + 2, y).modifier.contains(Modifier::REVERSED),
                    "{fixture}: the selected row is reversed"
                );
                assert_eq!(
                    plain.screen(width, height),
                    render(Theme::teal()).screen(width, height),
                    "{fixture}"
                );
            }
        }
    }

    #[test]
    fn the_active_pill_in_the_strip_is_reversed_without_colour() {
        let mut session = Session::running();
        session.model.theme = Theme::plain();
        session.model.motion.on = false;
        session.show(Screen::Campaign, "campaign_early");
        let (x, y) = session.find(" days ");
        assert!(session.cell(x + 1, y).modifier.contains(Modifier::REVERSED));
        let (x, y) = session.find("segments  ");
        assert!(!session.cell(x + 1, y).modifier.contains(Modifier::REVERSED));
    }

    #[test]
    fn nothing_wider_than_the_terminal_is_drawn_when_the_chips_are_many() {
        let session = at(80, 24, Screen::Campaign, "campaign_early");
        let lines = session.lines(80, 24);
        let footer = lines.last().expect("footer");
        assert!(footer.chars().count() <= 80);
        assert!(footer.contains("?  help") && footer.contains("q  quit"));
        assert!(
            !footer.contains("F5"),
            "the refresh chip is the first to go"
        );
    }
}
