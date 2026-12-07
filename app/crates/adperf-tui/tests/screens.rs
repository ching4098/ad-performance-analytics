mod common;

use adperf_client::service::Reply;
use adperf_client::startup::{Failure, Step};
use adperf_tui::model::{Answer, Model, Msg, Screen, ServiceState};
use adperf_tui::reading;
use common::{PORT, Session, line_with};
use crossterm::event::KeyCode;
use serde_json::json;

fn overview() -> Session {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_ready");
    session
}

#[test]
fn the_overview_shows_each_campaign_with_its_numbers_and_range_bar() {
    let lines = overview().lines(80, 24);
    assert!(line_with(&lines, "Campaign").contains("So far"));
    let c1 = line_with(&lines, "C1");
    assert!(c1.contains("474"), "{c1}");
    assert!(c1.contains("637"), "{c1}");
    assert!(c1.contains("10.99"), "{c1}");
    assert!(c1.contains('├') && c1.contains('┤') && c1.contains('●') && c1.contains('▒'));
    assert!(line_with(&lines, "C4").contains("294"));
    assert!(lines.iter().any(|l| l.contains("4 of 4 campaigns")));
}

#[test]
fn the_overview_frame_has_tabs_a_status_line_and_the_keys_of_the_screen() {
    let lines = overview().lines(80, 24);
    let tabs = &lines[0];
    assert!(tabs.contains("[1 Overview]"), "{tabs}");
    assert!(tabs.contains("2 Brief (4)"), "{tabs}");
    assert!(tabs.contains("? help  q quit"), "{tabs}");
    let status = line_with(&lines, "service 127.0.0.1:54060");
    assert!(status.contains("as of 2026-01-09"), "{status}");
    let hints = lines.last().expect("hints");
    assert!(
        hints.contains("b Brief") && hints.contains("j/k Move") && hints.contains("F5 Refresh")
    );
}

#[test]
fn the_overview_says_what_waits_and_what_is_missing() {
    let screen = overview()
        .screen(80, 24)
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ");
    assert!(screen.contains("Waiting on you: 4 recommendations. Press b for the Brief."));
    assert!(screen.contains("Missing"));
    assert!(screen.contains("Which segment is best in each campaign, by conversion rate"));
    assert!(screen.contains("Segments are ranked by click rate instead"));
}

#[test]
fn the_cursor_row_follows_j_and_k() {
    let mut session = overview();
    let reversed = |session: &Session| -> String {
        use ratatui::Terminal;
        use ratatui::backend::TestBackend;
        use ratatui::style::Modifier;
        let mut terminal = Terminal::new(TestBackend::new(80, 24)).expect("terminal");
        terminal
            .draw(|frame| adperf_tui::view::view(&session.model, frame))
            .expect("draw");
        let buffer = terminal.backend().buffer().clone();
        (0..24)
            .find(|&y| buffer[(1, y)].modifier.contains(Modifier::REVERSED))
            .map(|y| {
                (0..80)
                    .map(|x| buffer[(x, y)].symbol().to_owned())
                    .collect::<String>()
            })
            .expect("a cursor row")
    };
    assert!(reversed(&session).contains("C1"));
    session.keys("jj");
    assert!(reversed(&session).contains("C3"));
    session.keys("k");
    assert!(reversed(&session).contains("C2"));
}

#[test]
fn the_range_bar_is_wider_at_120_columns_and_a_sidebar_replaces_the_tab_row() {
    let narrow = overview().lines(80, 24);
    let wide = overview().lines(120, 36);
    let width = |lines: &[String]| {
        let row = line_with(lines, "C1");
        row.chars().filter(|c| "▒├─●┤".contains(*c)).count()
    };
    assert!(width(&wide) > width(&narrow));
    assert!(wide[0].contains("adperf"));
    assert!(wide.iter().any(|l| l.starts_with("  2 Brief (4)")));
    assert!(!wide[0].contains("? help  q quit  "));
}

#[test]
fn a_window_under_80_by_24_asks_for_a_bigger_one() {
    assert!(
        overview()
            .screen(79, 30)
            .contains("Make this window at least 80 by 24.")
    );
    assert!(
        overview()
            .screen(100, 23)
            .contains("Make this window at least 80 by 24.")
    );
}

#[test]
fn the_ascii_range_bar_keeps_all_three_parts() {
    let mut session = overview();
    session.model.ascii = true;
    let screen = session.screen(80, 24);
    let c1 = screen.lines().find(|l| l.contains("C1")).expect("C1 row");
    assert!(c1.contains('[') && c1.contains(']') && c1.contains('*') && c1.contains('.'));
    assert!(!screen.contains('▒') && !screen.contains('●'));
}

#[test]
fn no_uploads_shows_the_first_run_message_and_the_engines_next_step() {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_no_uploads");
    let screen = session.screen(80, 24);
    assert!(screen.contains("Nothing uploaded yet"));
    assert!(screen.contains("Nothing has been uploaded yet. Upload an export to begin."));
    assert!(screen.contains("Next step"));
    assert!(screen.contains("Choose an export"));
    assert!(!screen.contains("0 of 0"));
}

#[test]
fn computing_shows_the_jobs_sentence_and_no_numbers() {
    let mut session = Session::running();
    session.load(Screen::Overview, "state_computing");
    let screen = session.screen(80, 24);
    assert!(screen.contains("Working on it"));
    assert!(screen.contains("Updating the answer."));
    assert!(
        line_with(&session.lines(80, 24), "service 127.0.0.1").contains("Updating the answer.")
    );
    assert!(!screen.contains("Campaign"));
}

#[test]
fn failed_shows_the_engines_sentence_and_what_to_do() {
    let mut session = Session::running();
    session.load(Screen::Overview, "state_failed");
    let screen = session.screen(80, 24);
    assert!(screen.contains("Something went wrong"));
    assert!(screen.contains("The recompute did not finish."));
    assert!(screen.contains("Upload again, or restart the service."));
}

#[test]
fn stale_keeps_the_rows_under_a_banner() {
    let mut session = Session::running();
    session.load(Screen::Overview, "state_stale");
    let screen = session.screen(80, 24);
    assert!(screen.contains("These numbers are from before the latest change."));
    assert!(screen.contains("Waiting to update the answer."));
    assert!(screen.contains("C1"));
    assert!(screen.contains("637"));
}

#[test]
fn loading_says_so_instead_of_showing_zeros() {
    let screen = Session::running().screen(80, 24);
    assert!(screen.contains("Loading"));
    assert!(!screen.contains("0 of"));
}

#[test]
fn a_refusal_shows_the_services_sentence() {
    let body = json!({
        "contract": "1.8.0",
        "command": "home",
        "as_of": "2026-01-09",
        "data": {"code": "service.busy", "text": "The service is busy. Try again in a moment."}
    });
    let load = reading::home(Reply { status: 503, body });
    let mut session = Session::running();
    session.send(Msg::Answer(Answer::Overview(load)));
    assert!(
        session
            .screen(80, 24)
            .contains("The service is busy. Try again in a moment.")
    );
}

#[test]
fn an_unreadable_answer_says_what_it_could_not_read() {
    let load = reading::home(Reply {
        status: 200,
        body: json!({"data": {"campaigns": "none"}}),
    });
    let mut session = Session::running();
    session.send(Msg::Answer(Answer::Overview(load)));
    assert!(
        session
            .screen(80, 24)
            .contains("Where will my campaigns end up")
    );
    assert!(matches!(
        session.model.overview.load,
        adperf_tui::model::Load::Broken(_)
    ));
}

#[test]
fn pressing_2_shows_the_brief_with_its_advice_and_notes() {
    let mut session = overview();
    session.keys("2");
    assert!(session.screen(80, 24).contains("Loading"));
    session.load(Screen::Brief, "brief_ready");
    let screen = session.screen(80, 24);
    assert!(screen.contains("What should I change, and how did the last advice go?"));
    assert!(screen.contains("Today (2 shown, 2 held back)"));
    assert!(screen.contains("For \"C4\", favour device mobile over device desktop"));
    assert!(screen.contains("Chance it holds: over 95%."));
    assert!(screen.contains("2 more recommendation(s) held back"));
    assert!(session.lines(80, 24)[0].contains("[2 Brief (4)]"));
}

#[test]
fn the_brief_shows_how_earlier_advice_went() {
    let mut session = Session::running();
    session.keys("2");
    session.load(Screen::Brief, "brief_followups");
    let screen = session.screen(80, 24);
    assert!(screen.contains("How earlier advice went"));
    assert!(screen.contains("Today (2 shown, 0 held back)"));
}

#[test]
fn the_brief_marks_the_selected_advice() {
    let mut session = Session::running();
    session.keys("2");
    session.load(Screen::Brief, "brief_ready");
    let marked = |session: &Session| {
        session
            .lines(80, 24)
            .into_iter()
            .filter(|l| l.starts_with(" > "))
            .collect::<Vec<_>>()
    };
    let first = marked(&session);
    assert_eq!(first.len(), 1);
    assert!(first[0].contains("C4"), "{first:?}");
    session.keys("j");
    let second = marked(&session);
    assert_eq!(second.len(), 1);
    assert!(second[0].contains("C1"), "{second:?}");
}

#[test]
fn b_from_the_overview_lands_on_the_brief() {
    let mut session = overview();
    session.keys("b");
    session.load(Screen::Brief, "brief_ready");
    assert!(session.lines(80, 24)[0].contains("[2 Brief (4)]"));
    session.keys("1");
    assert!(session.screen(80, 24).contains("C1"));
}

#[test]
fn help_lists_the_live_keys_of_the_screen_and_closes_with_esc() {
    let mut session = overview();
    session.keys("?");
    let screen = session.screen(80, 24);
    assert!(screen.contains("Help: Overview"));
    assert!(screen.contains("Move down"));
    assert!(screen.contains("Refresh now"));
    assert!(screen.contains("Jump to the Brief"));
    assert!(!screen.contains("C1"));
    session.key(KeyCode::Esc);
    assert!(session.screen(80, 24).contains("C1"));
    session.keys("2?");
    assert!(!session.screen(80, 24).contains("Jump to the Brief"));
}

#[test]
fn starting_shows_the_steps_before_any_screen() {
    let mut session = Session {
        model: Model::new(false),
        effects: Vec::new(),
    };
    session.send(Msg::Service(ServiceState::Starting(Step::Launching)));
    let screen = session.screen(80, 24);
    assert!(screen.contains("Starting adperf"));
    assert!(screen.contains("Looking for the engine"));
    assert!(screen.contains("Starting it"));
    assert!(screen.contains("Opening your data"));
    assert!(!screen.contains("Campaign"));
}

fn failed(failure: Failure) -> String {
    let mut session = Session::running();
    session.send(Msg::Service(ServiceState::Failed(failure)));
    session.screen(80, 24)
}

#[test]
fn a_start_that_failed_says_why_and_whether_to_try_again() {
    let in_use = failed(Failure::DataInUse {
        pid: Some(4242),
        port: Some(1),
        line: "error: the data folder is in use by pid 4242".into(),
    });
    assert!(in_use.contains("Your data is in use"));
    assert!(in_use.contains("(process 4242)"));
    assert!(in_use.contains("F5 tries again."));

    let exited = failed(Failure::EngineExited {
        code: Some(3),
        line: "error: boom".into(),
    });
    assert!(exited.contains("The engine did not start"));
    assert!(exited.contains("Your data is safe."));
    assert!(exited.contains("exit code 3: error: boom"));

    let missing = failed(Failure::EngineMissing {
        command: "adperf serve".into(),
        reason: "not found".into(),
    });
    assert!(missing.contains("adperf serve: not found"));

    let timed = failed(Failure::TimedOut {
        waited_secs: 45,
        line: String::new(),
    });
    assert!(timed.contains("no answer after 45 s"));

    let old = failed(Failure::ContractMismatch {
        engine_contract: "2.0.0".into(),
        supported_major: 1,
    });
    assert!(old.contains("This version of adperf is out of date"));
    assert!(!old.contains("F5 tries again."));
    assert!(old.contains("engine contract 2.0.0"));
}

#[test]
fn the_status_line_names_the_port_only_once_the_service_runs() {
    let mut session = Session::running();
    assert!(
        session
            .screen(80, 24)
            .contains(&format!("service 127.0.0.1:{PORT}"))
    );
    session.send(Msg::Service(ServiceState::Starting(Step::Looking)));
    assert!(session.screen(80, 24).contains("starting"));
}
