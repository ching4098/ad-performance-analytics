mod common;

use adperf_tui::model::{Msg, Screen};
use adperf_tui::theme::Theme;
use common::*;
use crossterm::event::KeyCode;
use ratatui::style::{Color, Modifier};

const NARROW: (u16, u16) = (80, 24);
const WIDE: (u16, u16) = (120, 36);

fn at(size: (u16, u16), screen: Screen, fixture: &str) -> Session {
    let mut session = Session::running();
    session.send(Msg::Resize(size.0, size.1));
    session.model.motion.on = false;
    session.show(screen, fixture);
    session
}

fn squeezed(session: &Session) -> String {
    let (w, h) = session.model.size;
    session
        .lines(w, h)
        .join(" ")
        .replace('│', " ")
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

mod record {
    use super::*;

    #[test]
    fn the_scored_record_lists_every_kind_with_its_count_range_share_and_honesty_label() {
        for size in [NARROW, WIDE] {
            let session = at(size, Screen::Record, "track_record_scored");
            let lines = session.lines(size.0, size.1);
            let first = line_with(&lines, "▌ Campaign total");
            assert!(first.contains("100%"), "{first}");
            assert!(first.contains("Too few to judge"), "{first}");
            assert!(first.contains('┊') && first.contains('●'), "{first}");
            assert!(lines.iter().any(|l| l.contains("Too wide")));
            let text = squeezed(&session);
            assert!(text.contains("by when the forecast was made"), "{text}");
            assert!(text.contains("kind of forecast"));
            assert!(text.contains("15 kinds scored"));
            assert!(text.contains("aim 80%"));
        }
    }

    #[test]
    fn the_selected_kind_shows_the_engines_own_sentences_and_moving_swaps_them() {
        for size in [NARROW, WIDE] {
            let mut session = at(size, Screen::Record, "track_record_scored");
            let text = squeezed(&session);
            assert!(text.contains("Too few scored forecasts to judge: 4 so far."));
            assert!(
                text.contains(
                    "Of 4 forecasts made at conversions, 100% landed in range (aim 80%)."
                )
            );
            assert!(text.contains("95% interval 51% to 100%"), "{text}");
            session.key(KeyCode::Down);
            let text = squeezed(&session);
            assert!(
                text.contains("The ranges are too wide: more landed inside than the 80% aimed at.")
            );
            assert!(text.contains(
                "Of 48 forecasts made at conversions,short_history, 100% landed in range (aim 80%)."
            ));
        }
    }

    #[test]
    fn a_share_is_shown_in_whole_percent_unless_rounding_would_hide_a_miss_of_the_aim() {
        let session = at(WIDE, Screen::Record, "track_record_scored");
        let text = session.lines(WIDE.0, WIDE.1).join("\n");
        assert!(text.contains(" 94% ") && text.contains(" 99% "), "{text}");
        assert!(!text.contains("0.94"));
    }

    #[test]
    fn the_cursor_runs_across_both_tables_and_scrolls_the_list() {
        let mut session = at(NARROW, Screen::Record, "track_record_scored");
        session.keys("G");
        let lines = session.lines(NARROW.0, NARROW.1);
        let selected = line_with(&lines, "▌");
        assert!(selected.contains("Segment ranking"), "{selected}");
        assert!(lines.iter().any(|l| l.contains("by size")));
        assert!(squeezed(&session).contains("Segment ranking"));
    }

    #[test]
    fn nothing_scored_says_so_in_the_engines_words_for_each_table_and_draws_no_row() {
        for size in [NARROW, WIDE] {
            let session = at(size, Screen::Record, "track_record_empty");
            let lines = session.lines(size.0, size.1);
            let said = lines
                .iter()
                .filter(|l| l.contains("No forecast has been scored yet."))
                .count();
            assert_eq!(said, 2, "{}", lines.join("\n"));
            assert!(!lines.iter().any(|l| l.contains('▌')));
            assert!(!lines.iter().any(|l| l.contains("this kind")));
        }
    }

    #[test]
    fn a_click_on_a_row_selects_it() {
        let mut session = at(WIDE, Screen::Record, "track_record_scored");
        let (x, y) = session.find("made 3 days in");
        session.click(x, y);
        assert!(squeezed(&session).contains("Of 64 forecasts"));
    }

    #[test]
    fn the_four_states_draw_for_the_record() {
        for (fixture, words) in [
            ("state_computing", "working on it"),
            ("state_failed", "something went wrong"),
            (
                "state_stale_record",
                "These numbers are from before the latest change.",
            ),
            ("home_no_uploads", "nothing uploaded yet"),
        ] {
            for size in [NARROW, WIDE] {
                let session = at(size, Screen::Record, fixture);
                assert!(
                    squeezed(&session).contains(words),
                    "{fixture}\n{}",
                    squeezed(&session)
                );
            }
        }
        let stale = at(NARROW, Screen::Record, "state_stale_record");
        assert!(
            squeezed(&stale).contains("Campaign total"),
            "rows stay under the banner"
        );
    }

    #[test]
    fn digit_four_asks_for_the_track_record_once() {
        let mut session = Session::running();
        session.effects.clear();
        session.keys("4");
        session.keys("4");
        assert_eq!(
            session
                .effects
                .iter()
                .filter(|e| format!("{e:?}").contains("Record"))
                .count(),
            1
        );
    }
}

mod data {
    use super::*;

    #[test]
    fn each_question_shows_ready_or_what_it_needs_in_the_engines_words() {
        for size in [NARROW, WIDE] {
            let session = at(size, Screen::Data, "readiness_early");
            let lines = session.lines(size.0, size.1);
            assert!(
                line_with(
                    &lines,
                    "▌ Which segment is best in each campaign, by click rate"
                )
                .len()
                    > 10
            );
            assert!(
                lines
                    .iter()
                    .any(|l| l.trim_start_matches(['│', ' ']).starts_with("ready"))
            );
            let text = squeezed(&session);
            assert!(text.contains("3 of 5 ready"), "{text}");
            assert!(text.contains(
                "Segments are ranked by click rate instead: the export has impressions."
            ));
        }
    }

    #[test]
    fn the_detail_holds_every_reason_and_next_step_of_the_selected_question() {
        let mut session = at(WIDE, Screen::Data, "readiness_early");
        session.key(KeyCode::Down);
        session.key(KeyCode::Down);
        session.key(KeyCode::Down);
        let text = squeezed(&session);
        assert!(
            text.contains("Needs the same dates uploaded again 30 or more days after delivery"),
            "{text}"
        );
        assert!(text.contains("next: Upload the same dates again on or after 2026-02-08"));
        assert!(text.contains("by campaign"));
    }

    #[test]
    fn the_uploads_panel_lists_the_newest_files_the_service_holds_and_counts_the_rest() {
        let held = fixture("uploads_ready")["data"]["uploads"]
            .as_array()
            .expect("uploads")
            .clone();
        for size in [NARROW, WIDE] {
            let mut session = at(size, Screen::Data, "readiness_early");
            session.load_uploads("uploads_ready");
            let text = squeezed(&session);
            for upload in held.iter().rev().take(2) {
                let file = upload["file"].as_str().expect("file");
                let row = format!(
                    "{} {} rows",
                    upload["known_at"].as_str().expect("known_at"),
                    upload["rows"]
                );
                assert!(text.contains(file), "{file} in {text}");
                assert!(text.contains(&row), "{row} in {text}");
            }
            assert!(text.contains(&format!("{} more", held.len() - 2)), "{text}");
            assert!(!text.contains("no route that lists"));
        }
    }

    #[test]
    fn the_uploads_panel_says_so_while_the_list_is_loading_and_when_nothing_is_uploaded() {
        let mut session = at(WIDE, Screen::Data, "readiness_early");
        assert!(squeezed(&session).contains("loading"));
        session.load_uploads("uploads_no_uploads");
        let text = squeezed(&session);
        assert!(text.contains("Nothing has been uploaded yet."), "{text}");
        assert!(!text.contains("loading"), "{text}");
    }

    #[test]
    fn the_states_draw_for_data() {
        for (fixture, words) in [
            ("state_computing", "working on it"),
            ("state_failed", "something went wrong"),
            (
                "state_stale_data",
                "These numbers are from before the latest change.",
            ),
            ("home_no_uploads", "nothing uploaded yet"),
        ] {
            let session = at(NARROW, Screen::Data, fixture);
            assert!(squeezed(&session).contains(words), "{fixture}");
        }
    }
}

mod looks {
    use super::*;

    const CASES: &[(Screen, &str)] = &[
        (Screen::Record, "track_record_scored"),
        (Screen::Record, "track_record_empty"),
        (Screen::Record, "state_stale_record"),
        (Screen::Data, "readiness_early"),
        (Screen::Data, "state_stale_data"),
    ];

    #[test]
    fn ascii_mode_draws_only_ascii_on_the_record_and_data_screens() {
        for (screen, fixture) in CASES {
            for size in [NARROW, WIDE] {
                let mut session = Session::running();
                session.send(Msg::Resize(size.0, size.1));
                session.model.ascii = true;
                session.model.motion.on = false;
                session.show(*screen, fixture);
                let text = session.screen(size.0, size.1);
                assert!(text.is_ascii(), "{fixture} {size:?}:\n{text}");
            }
        }
        let mut session = Session::running();
        session.model.ascii = true;
        session.model.motion.on = false;
        session.show(Screen::Record, "track_record_scored");
        let text = session.screen(120, 36);
        assert!(
            text.contains('|') && text.contains('*') && text.contains('='),
            "{text}"
        );
    }

    #[test]
    fn without_colour_nothing_is_coloured_and_the_layout_matches_teal() {
        for (screen, fixture) in CASES {
            for size in [NARROW, WIDE] {
                let render = |theme: Theme| {
                    let mut session = Session::running();
                    session.send(Msg::Resize(size.0, size.1));
                    session.model.theme = theme;
                    session.model.motion.on = false;
                    session.show(*screen, fixture);
                    session
                };
                let plain = render(Theme::plain());
                let buffer = plain.buffer();
                for y in 0..size.1 {
                    for x in 0..size.0 {
                        let cell = buffer[(x, y)].clone();
                        assert_eq!(cell.fg, Color::Reset, "{fixture} fg at {x},{y}");
                        assert_eq!(cell.bg, Color::Reset, "{fixture} bg at {x},{y}");
                    }
                }
                if plain.model.record.load.answer().is_some()
                    || plain.model.data.load.answer().is_some()
                {
                    let has_rows = *fixture != "track_record_empty";
                    if has_rows {
                        let (x, y) = plain.find("▌");
                        assert!(plain.cell(x + 2, y).modifier.contains(Modifier::REVERSED));
                    }
                }
                assert_eq!(
                    plain.screen(size.0, size.1),
                    render(Theme::teal()).screen(size.0, size.1),
                    "{fixture}"
                );
            }
        }
    }

    #[test]
    fn five_tabs_and_the_status_fit_at_80_columns_and_the_active_one_is_named() {
        for screen in [Screen::Record, Screen::Data] {
            let fixture = if screen == Screen::Record {
                "track_record_scored"
            } else {
                "readiness_early"
            };
            let session = at(NARROW, screen, fixture);
            let lines = session.lines(NARROW.0, NARROW.1);
            let header = line_with(&lines, "adperf");
            assert!(
                header.contains("4 record") && header.contains("5 data"),
                "{header}"
            );
            assert!(header.contains("live"), "{header}");
        }
    }
}
