mod common;

use adperf_client::service::Reply;
use adperf_client::startup::{Failure, Step};
use adperf_tui::model::{Answer, Model, Msg, Screen, ServiceState};
use adperf_tui::reading;
use adperf_tui::theme::Theme;
use common::{PORT, Session, line_with};
use crossterm::event::KeyCode;
use ratatui::style::{Color, Modifier};
use serde_json::json;

fn at(width: u16, height: u16, screen: Screen, fixture: &str) -> Session {
    let mut session = Session::running();
    session.send(Msg::Resize(width, height));
    if screen == Screen::Brief {
        session.keys("2");
    }
    session.load(screen, fixture);
    session
}

fn overview() -> Session {
    at(80, 24, Screen::Overview, "home_ready")
}

fn wide() -> Session {
    at(120, 36, Screen::Overview, "home_ready")
}

fn squeezed(session: &Session, width: u16, height: u16) -> String {
    session
        .screen(width, height)
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

fn row_of(lines: &[String], needle: &str) -> usize {
    lines
        .iter()
        .position(|l| l.contains(needle))
        .unwrap_or_else(|| panic!("no line holds {needle:?} in\n{}", lines.join("\n")))
}

fn teal() -> Theme {
    Theme::teal()
}

#[test]
fn the_narrow_overview_stacks_campaigns_then_selected_then_needs_you_and_missing() {
    let lines = overview().lines(80, 24);
    let campaigns = row_of(&lines, "╭ campaigns");
    let selected = row_of(&lines, "╭ selected · C1");
    let needs = row_of(&lines, "╭ needs you");
    assert!(campaigns < selected && selected < needs, "{lines:?}");
    assert!(
        lines[needs].contains("⚠ missing data (2)"),
        "{}",
        lines[needs]
    );
    assert!(lines.iter().all(|l| l.chars().count() <= 80));
    assert!(lines.iter().any(|l| l.contains("4 of 4")));
}

#[test]
fn every_campaign_row_is_one_continuous_track_with_its_numbers() {
    let lines = overview().lines(80, 24);
    assert!(line_with(&lines, "range (80%)").contains("so far"));
    let c1 = line_with(&lines, "C1");
    assert!(
        c1.contains("474") && c1.contains("637") && c1.contains("10.99"),
        "{c1}"
    );
    for glyph in ['█', '─', '▄', '●'] {
        assert!(c1.contains(glyph), "{glyph} missing in {c1}");
    }
    let order = |glyph: char| c1.find(glyph).expect("glyph");
    assert!(order('█') < order('─') && order('─') < order('▄') && order('▄') < order('●'));
    let track: String = c1.chars().filter(|c| "█─▄●".contains(*c)).collect();
    assert!(track.chars().count() >= 30, "{track}");
    assert!(line_with(&lines, "seen so far").contains("best estimate"));
    assert!(line_with(&lines, "seen so far").starts_with('╰'));
}

#[test]
fn the_wide_overview_has_tiles_a_full_width_table_and_side_panels() {
    let lines = wide().lines(120, 36);
    let tiles = row_of(&lines, "╭ campaigns ─");
    for title in ["leading", "needs you", "missing data"] {
        assert!(lines[tiles].contains(title), "{title} in {}", lines[tiles]);
    }
    let values = &lines[tiles + 1];
    assert!(
        values.contains("4 of 4") && values.contains("C1"),
        "{values}"
    );
    assert!(lines[tiles + 2].contains("about 637 conversions"));
    assert!(lines[tiles + 2].contains("recommendations"));
    assert!(lines[tiles + 2].contains("analyses unavailable"));
    let table = line_with(&lines, "C1            474");
    let bar = table.chars().filter(|c| "█─▄●".contains(*c)).count();
    assert!(bar >= 30, "{table}");
    assert!(table.contains("selected") || table.contains('│'));
    let screen = squeezed(&wide(), 120, 36);
    assert!(screen.contains("selected · C1"));
    assert!(screen.contains("best estimate 637 ▲ +163 to come"));
    assert!(screen.contains("80% range 585 to 694"));
    assert!(screen.contains("cost/conv. 10.99"));
    assert!(screen.contains("▼ -26% vs 14.77 so far"));
    assert!(screen.contains("settles 2026-01-16"));
    assert!(screen.contains("flags immature, uncalibrated"));
    assert!(screen.contains("4 recommendations") && screen.contains("waiting on you."));
    assert!(screen.contains("⚠ missing data (2)"));
    assert!(screen.contains("Which segment is best"));
}

#[test]
fn tiles_only_show_numbers_the_payload_carries() {
    let screen = squeezed(&wide(), 120, 36);
    assert!(screen.contains("4 of 4") && screen.contains("read by the engine"));
    let mut empty = Session::running();
    empty.load(Screen::Overview, "home_no_totals");
    let lines = empty.lines(120, 36);
    assert!(!lines.iter().any(|l| l.contains("0 of 0")));
}

#[test]
fn the_selected_panel_follows_the_cursor() {
    let mut session = wide();
    session.keys("jj");
    let screen = squeezed(&session, 120, 36);
    assert!(screen.contains("selected · C3"));
    assert!(screen.contains("C3, 03 Jan to 09 Jan"));
    assert!(screen.contains("cost/conv. 10.11"));
}

#[test]
fn the_active_tab_is_a_filled_pill_and_the_other_is_not() {
    let session = overview();
    let accent = teal().accent.fg.expect("accent");
    let (x, y) = session.find("1 overview");
    let active = session.cell(x, y);
    assert_eq!(active.bg, accent);
    assert_ne!(active.fg, accent);
    let (x, y) = session.find("2 brief");
    assert_ne!(session.cell(x, y).bg, accent);
}

#[test]
fn footer_keys_are_chips_with_a_filled_key_and_a_muted_label() {
    let session = overview();
    let theme = teal();
    let chip_bg = theme.chip.bg.expect("chip");
    let (x, y) = session.find(" q ");
    assert_eq!(session.cell(x + 1, y).bg, chip_bg);
    let (x, y) = session.find("quit");
    assert_ne!(session.cell(x, y).bg, chip_bg);
    assert_eq!(session.cell(x, y).fg, theme.muted.fg.expect("muted"));
    let last = session.lines(80, 24).pop().expect("hints");
    for label in [
        "b  brief",
        "j  down",
        "k  up",
        "u  upload",
        "?  help",
        "q  quit",
    ] {
        assert!(last.contains(label), "{label} in {last}");
    }
}

#[test]
fn column_headers_use_the_dim_accent_and_rows_are_zebra_striped_with_a_stronger_selection() {
    let session = overview();
    let theme = teal();
    let (x, y) = session.find("campaign   so far");
    assert_eq!(session.cell(x, y).fg, theme.accent_dim.fg.expect("dim"));
    let (x, y) = session.find("C1");
    assert_eq!(
        session.cell(x, y).bg,
        theme.selection.bg.expect("selection")
    );
    assert!(session.cell(x - 2, y).symbol() == "▌");
    let (x, y) = session.find("C2");
    assert_eq!(session.cell(x, y).bg, theme.zebra.bg.expect("zebra"));
    let (x, y) = session.find("C3");
    assert_eq!(session.cell(x, y).bg, theme.bg.bg.expect("ground"));
}

#[test]
fn direction_is_coloured_and_always_paired_with_a_sign() {
    let session = overview();
    let theme = teal();
    let (x, y) = session.find("▼ 10.99");
    assert_eq!(session.cell(x, y).fg, theme.good.fg.expect("good"));
    let (x, y) = session.find("⚠ missing");
    assert_eq!(session.cell(x, y).fg, theme.warn.fg.expect("warn"));
    let wide = wide();
    let (x, y) = wide.find("▲ +163 to come");
    assert_eq!(wide.cell(x, y).fg, theme.good.fg.expect("good"));
    let (x, y) = wide.find("╭ ⚠ missing data (2)");
    assert_eq!(wide.cell(x, y).fg, theme.warn.fg.expect("warn"));
}

#[test]
fn the_focused_panel_wears_the_accent_border_and_the_others_do_not() {
    let mut session = wide();
    let theme = teal();
    let (x, y) = session.find("╭ campaigns ─────");
    let table = (x, y + 4);
    assert_eq!(
        session.cell(table.0, table.1).fg,
        theme.accent.fg.expect("accent")
    );
    let (sx, sy) = session.find("╭ selected");
    assert_eq!(session.cell(sx, sy).fg, theme.border.fg.expect("border"));
    session.click(sx + 3, sy + 2);
    assert_eq!(session.cell(sx, sy).fg, theme.accent.fg.expect("accent"));
    assert_eq!(
        session.cell(table.0, table.1).fg,
        theme.border.fg.expect("border")
    );
}

#[test]
fn without_colour_the_layout_is_the_same_and_the_cells_carry_no_colour() {
    let mut session = wide();
    session.model.theme = Theme::plain();
    session.model.motion.on = false;
    let (width, height) = (120u16, 36u16);
    let buffer = session.buffer();
    for y in 0..height {
        for x in 0..width {
            let cell = buffer[(x, y)].clone();
            assert_eq!(cell.fg, Color::Reset, "fg at {x},{y}");
            assert_eq!(cell.bg, Color::Reset, "bg at {x},{y}");
        }
    }
    let (x, y) = session.find("1 overview");
    assert!(session.cell(x, y).modifier.contains(Modifier::REVERSED));
    let (x, y) = session.find("▌ C1");
    assert!(session.cell(x + 2, y).modifier.contains(Modifier::REVERSED));
    let (x, y) = session.find("q  quit");
    assert!(session.cell(x, y).modifier.contains(Modifier::REVERSED));
    assert!(!session.cell(x + 4, y).modifier.contains(Modifier::REVERSED));
    let lines = session.lines(120, 36);
    assert!(lines.iter().any(|l| l.contains("▼ 10.99")));
    assert!(lines.iter().any(|l| l.contains("⚠ missing data")));
}

#[test]
fn a_window_over_the_cap_is_centred_and_the_track_widens_with_it() {
    let narrow = overview().lines(80, 24);
    let wide = at(160, 36, Screen::Overview, "home_ready").lines(160, 36);
    let track = |lines: &[String]| {
        line_with(lines, "C1            474")
            .chars()
            .filter(|c| "█─▄●".contains(*c))
            .count()
    };
    assert!(track(&wide) > track(&narrow));
    let edge = wide[0].chars().take_while(|c| *c == ' ').count();
    assert_eq!(edge, 11, "{:?}", wide[0]);
}

#[test]
fn a_window_under_80_by_24_asks_for_a_bigger_one() {
    assert!(
        overview()
            .screen(79, 30)
            .contains("make this window at least 80 by 24.")
    );
    assert!(
        overview()
            .screen(100, 23)
            .contains("make this window at least 80 by 24.")
    );
}

#[test]
fn the_ascii_track_keeps_all_its_parts_and_the_panels_use_plain_corners() {
    let mut session = overview();
    session.model.ascii = true;
    let screen = session.screen(80, 24);
    let c1 = screen.lines().find(|l| l.contains("C1")).expect("C1 row");
    for glyph in ['#', '.', '=', '*'] {
        assert!(c1.contains(glyph), "{glyph} in {c1}");
    }
    assert!(!screen.contains('▄') && !screen.contains('●') && !screen.contains('╭'));
    assert!(screen.contains("+ campaigns"));
    assert!(screen.contains("! missing data"));
}

#[test]
fn no_uploads_shows_the_first_run_message_and_the_engines_next_step() {
    let mut session = Session::running();
    session.load(Screen::Overview, "home_no_uploads");
    let screen = session.screen(80, 24);
    assert!(screen.contains("nothing uploaded yet"));
    assert!(screen.contains("Nothing has been uploaded yet. Upload an export to begin."));
    assert!(screen.contains("next step"));
    assert!(screen.contains("Choose an export"));
    assert!(!screen.contains("0 of 0"));
}

#[test]
fn computing_shows_the_jobs_sentence_and_no_numbers() {
    let mut session = Session::running();
    session.load(Screen::Overview, "state_computing");
    let screen = session.screen(80, 24);
    assert!(screen.contains("working on it"));
    assert!(screen.contains("Updating the answer."));
    assert!(!screen.contains("╭ campaigns"));
}

#[test]
fn failed_shows_the_engines_sentence_and_what_to_do() {
    let mut session = Session::running();
    session.load(Screen::Overview, "state_failed");
    let screen = session.screen(80, 24);
    assert!(screen.contains("something went wrong"));
    assert!(screen.contains("The recompute did not finish."));
    assert!(screen.contains("Upload again, or restart the service."));
}

#[test]
fn stale_keeps_the_rows_under_a_banner() {
    let mut session = Session::running();
    session.load(Screen::Overview, "state_stale");
    let screen = session
        .screen(80, 24)
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ");
    assert!(screen.contains("These numbers are from before the latest change."));
    assert!(screen.contains("Waiting to update the answer."));
    assert!(screen.contains("C1"));
    assert!(screen.contains("637"));
}

#[test]
fn loading_says_so_instead_of_showing_zeros() {
    let screen = Session::running().screen(80, 24);
    assert!(screen.contains("loading"));
    assert!(!screen.contains("0 of"));
}

#[test]
fn a_refusal_shows_the_services_sentence() {
    let body = json!({
        "contract": "1.14.0",
        "command": "home",
        "as_of": "2026-01-09",
        "data": {
            "code": "env.ledger_locked",
            "text": "Another process is using the ledger.",
            "kind": "ledger_locked",
            "field": "",
            "next_steps": [{"label": "Stop the service", "command": "adperf service stop"}]
        }
    });
    let load = reading::home(Reply { status: 503, body });
    let mut session = Session::running();
    session.send(Msg::Answer(Box::new(Answer::Overview(load))));
    assert!(
        session
            .screen(80, 24)
            .contains("Another process is using the ledger.")
    );
}

#[test]
fn an_unreadable_answer_says_what_it_could_not_read() {
    let load = reading::home(Reply {
        status: 200,
        body: json!({"data": {"campaigns": "none"}}),
    });
    let mut session = Session::running();
    session.send(Msg::Answer(Box::new(Answer::Overview(load))));
    assert!(
        session
            .screen(80, 24)
            .contains("where will my campaigns end up")
    );
    assert!(matches!(
        session.model.overview.load,
        adperf_tui::model::Load::Broken(_)
    ));
}

#[test]
fn the_brief_has_a_list_panel_and_a_detail_panel_for_the_selected_advice() {
    let session = at(120, 36, Screen::Brief, "brief_ready");
    let lines = session.lines(120, 36);
    let top = row_of(&lines, "╭ today · 2 shown, 2 held back");
    assert!(lines[top].contains("╭ recommendation 1"), "{}", lines[top]);
    let screen = squeezed(&session, 120, 36);
    assert!(screen.contains("For \"C4\", favour device mobile over device desktop"));
    assert!(screen.contains("Chance it holds: over 95%."));
    assert!(screen.contains("volume 441,000 impressions"));
    assert!(screen.contains("favour device = mobile"));
    assert!(screen.contains("over device = desktop"));
    assert!(screen.contains("verdict pending"));
    assert!(screen.contains("2 more recommendation(s) held back"));
    assert!(screen.contains("what should I change, and how did the last advice go?"));
}

#[test]
fn the_narrow_brief_stacks_list_detail_and_notes() {
    let session = at(80, 24, Screen::Brief, "brief_ready");
    let lines = session.lines(80, 24);
    let list = row_of(&lines, "╭ today");
    let detail = row_of(&lines, "╭ recommendation 1");
    let notes = row_of(&lines, "╭ notes");
    assert!(list < detail && detail < notes, "{lines:?}");
    assert!(lines.iter().all(|l| l.chars().count() <= 80));
}

#[test]
fn moving_in_the_brief_moves_the_marker_and_swaps_the_detail() {
    let mut session = at(120, 36, Screen::Brief, "brief_ready");
    let marked = |session: &Session| {
        session
            .lines(120, 36)
            .into_iter()
            .filter(|l| l.contains('▌'))
            .collect::<Vec<_>>()
            .join("\n")
    };
    assert!(marked(&session).contains("C4") && !marked(&session).contains("C1"));
    session.keys("j");
    assert!(marked(&session).contains("C1") && !marked(&session).contains("C4"));
    assert!(session.screen(120, 36).contains("╭ recommendation 2"));
}

#[test]
fn the_brief_shows_how_earlier_advice_went_with_a_sign_and_a_colour() {
    let session = at(120, 36, Screen::Brief, "brief_followups");
    let screen = squeezed(&session, 120, 36);
    assert!(screen.contains("how earlier advice went"));
    assert!(screen.contains("today · 2 shown, 0 held back"));
    let (x, y) = session.find("✓");
    assert_eq!(session.cell(x, y).fg, teal().good.fg.expect("good"));
}

#[test]
fn pressing_2_shows_loading_until_the_brief_arrives_and_marks_the_tab() {
    let mut session = overview();
    session.keys("2");
    assert!(session.screen(80, 24).contains("loading"));
    session.load(Screen::Brief, "brief_ready");
    let (x, y) = session.find("2 brief");
    assert_eq!(session.cell(x, y).bg, teal().accent.fg.expect("accent"));
}

#[test]
fn b_from_the_overview_lands_on_the_brief_and_1_comes_back() {
    let mut session = overview();
    session.keys("b");
    session.load(Screen::Brief, "brief_ready");
    assert!(session.screen(80, 24).contains("╭ today"));
    session.keys("1");
    assert!(session.screen(80, 24).contains("C1"));
}

#[test]
fn help_lists_the_live_keys_of_the_screen_and_closes_with_esc() {
    let mut session = overview();
    session.keys("?");
    let screen = session.screen(80, 24);
    assert!(screen.contains("help: overview"));
    assert!(screen.contains("move down"));
    assert!(screen.contains("refresh now"));
    assert!(screen.contains("jump to the brief"));
    assert!(!screen.contains("C1"));
    assert!(screen.contains("Esc  close"));
    session.key(KeyCode::Esc);
    assert!(session.screen(80, 24).contains("C1"));
    session.keys("2?");
    assert!(!session.screen(80, 24).contains("jump to the brief"));
}

#[test]
fn starting_shows_the_steps_before_any_screen() {
    let mut session = Session {
        model: Model::new(false),
        effects: Vec::new(),
    };
    session.send(Msg::Service(ServiceState::Starting(Step::Launching)));
    let screen = session.screen(80, 24);
    assert!(screen.contains("starting adperf"));
    assert!(screen.contains("looking for the engine"));
    assert!(screen.contains("starting it"));
    assert!(screen.contains("opening your data"));
    assert!(!screen.contains("╭ campaigns"));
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
    assert!(in_use.contains("your data is in use"));
    assert!(in_use.contains("(process 4242)"));
    assert!(in_use.contains("F5 try again"));

    let exited = failed(Failure::EngineExited {
        code: Some(3),
        line: "error: boom".into(),
    });
    assert!(exited.contains("the engine did not start"));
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
    assert!(old.contains("this version of adperf is out of date"));
    assert!(!old.contains("F5 try again"));
    assert!(old.contains("engine contract 2.0.0"));
}

#[test]
fn the_status_cell_names_the_port_only_once_the_service_runs() {
    let mut session = Session::running();
    assert!(session.screen(80, 24).contains(&format!("● live :{PORT}")));
    session.send(Msg::Service(ServiceState::Starting(Step::Looking)));
    assert!(session.screen(80, 24).contains("◌ starting…"));
    session.send(Msg::Service(ServiceState::Failed(Failure::TimedOut {
        waited_secs: 45,
        line: String::new(),
    })));
    assert!(session.screen(80, 24).contains("✕ not running"));
}

#[test]
fn one_blank_row_separates_the_subtitle_from_the_tiles_unless_the_terminal_is_24_rows() {
    let tall = wide().lines(120, 36);
    let subtitle = row_of(&tall, "where will my campaigns");
    assert!(tall[subtitle + 1].trim().is_empty(), "{tall:?}");
    assert!(tall[subtitle + 2].starts_with('╭'), "{tall:?}");
    let short = at(110, 24, Screen::Overview, "home_ready").lines(110, 24);
    let subtitle = row_of(&short, "where will my campaigns");
    assert!(short[subtitle + 1].starts_with('╭'), "{short:?}");
}

#[test]
fn the_footer_leaves_out_what_has_nothing_to_act_on() {
    for fixture in ["home_no_uploads", "state_computing", "state_failed"] {
        let lines = at(120, 36, Screen::Overview, fixture).lines(120, 36);
        let footer = lines[lines.len() - 1].clone();
        assert!(
            !footer.contains("down") && !footer.contains("k  up"),
            "{footer}"
        );
        assert!(
            footer.contains("refresh") && footer.contains("quit"),
            "{footer}"
        );
        let context = &lines[lines.len() - 2];
        assert!(
            !context.contains("hover") && !context.contains("click"),
            "{context}"
        );
    }
    let ready = wide().lines(120, 36);
    assert!(ready[ready.len() - 1].contains("down"));
    assert!(ready[ready.len() - 2].contains("hover a campaign"));
}

#[test]
fn the_campaigns_panel_stops_at_its_rows_on_a_tall_terminal() {
    let lines = at(200, 50, Screen::Overview, "home_ready").lines(200, 50);
    let top = lines
        .iter()
        .rposition(|l| l.trim_start().starts_with("╭ campaigns"))
        .expect("panel top");
    let bottom = row_of(&lines, "╰ █ seen so far");
    assert!(bottom - top <= 6, "{lines:?}");
}

#[test]
fn ascii_mode_draws_only_ascii_even_when_a_panel_is_cut_short() {
    for (screen, name) in [
        (Screen::Overview, "home_too_early"),
        (Screen::Brief, "brief_ready"),
        (Screen::Brief, "brief_followups"),
    ] {
        let mut session = Session::running();
        session.model.ascii = true;
        session.model.motion.on = false;
        if screen == Screen::Brief {
            session.keys("2");
        }
        session.load(screen, name);
        let text = session.screen(80, 24);
        assert!(text.is_ascii(), "{name} drew non-ASCII:\n{text}");
    }
}

fn overview_with_cost(so_far: f64, point: f64) -> String {
    let mut body = common::fixture("home_ready");
    for campaign in body["data"]["campaigns"].as_array_mut().expect("campaigns") {
        for figure in campaign["figures"].as_array_mut().expect("figures") {
            if figure["metric"] == "cpa" {
                figure["number"]["so_far"] = json!(so_far);
                figure["number"]["value"]["point"] = json!(point);
            }
        }
    }
    let mut session = Session::running();
    session.model.motion.on = false;
    session.send(Msg::Answer(Box::new(Answer::Overview(reading::home(
        Reply { status: 200, body },
    )))));
    session.screen(120, 36)
}

#[test]
fn the_cost_line_shows_a_direction_only_when_there_is_a_change_to_show() {
    for (so_far, point) in [(14.7, 14.7), (0.0, 10.9), (-3.0, 5.0)] {
        let text = overview_with_cost(so_far, point);
        assert!(
            !text.contains("+0%"),
            "zero change drawn as a change:\n{text}"
        );
        assert!(
            !text.contains("▲  vs") && !text.contains("▲ vs"),
            "arrow without a number:\n{text}"
        );
    }
    assert!(overview_with_cost(14.77, 10.99).contains("▼ -26% vs 14.77 so far"));
}

fn overview_with_to_come(so_far: f64, point: f64, width: u16, height: u16) -> String {
    let mut body = common::fixture("home_ready");
    for campaign in body["data"]["campaigns"].as_array_mut().expect("campaigns") {
        for figure in campaign["figures"].as_array_mut().expect("figures") {
            if figure["metric"] == "conversions" {
                figure["number"]["so_far"] = json!(so_far);
                figure["number"]["value"]["point"] = json!(point);
            }
        }
    }
    let mut session = Session::running();
    session.model.motion.on = false;
    session.send(Msg::Resize(width, height));
    session.send(Msg::Answer(Box::new(Answer::Overview(reading::home(
        Reply { status: 200, body },
    )))));
    session.screen(width, height)
}

#[test]
fn nothing_to_come_draws_no_arrow() {
    for (width, height) in [(120, 36), (80, 24)] {
        for (so_far, point) in [(637.0, 637.0), (637.0, 637.3), (637.0, 636.8)] {
            let text = overview_with_to_come(so_far, point, width, height);
            assert!(text.contains("0 to come"), "{text}");
            assert!(
                !text.contains("▲ 0 to come") && !text.contains("▼ 0 to come"),
                "arrow drawn for nothing to come:\n{text}"
            );
        }
    }
    assert!(overview_with_to_come(474.0, 637.0, 120, 36).contains("▲ +163 to come"));
}
