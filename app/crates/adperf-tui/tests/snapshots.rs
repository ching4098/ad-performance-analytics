mod common;

use adperf_tui::model::Screen;
use adperf_tui::theme::Theme;
use common::Session;

const CASES: &[(Screen, &str)] = &[
    (Screen::Overview, "home_ready"),
    (Screen::Overview, "home_no_uploads"),
    (Screen::Overview, "state_computing"),
    (Screen::Overview, "state_failed"),
    (Screen::Overview, "state_stale"),
    (Screen::Brief, "brief_ready"),
    (Screen::Brief, "brief_followups"),
    (Screen::Changes, "changes_shift"),
    (Screen::Changes, "changes_too_early"),
    (Screen::Changes, "state_computing"),
    (Screen::Changes, "state_stale_changes"),
    (Screen::Campaign, "campaign_early"),
    (Screen::Campaign, "state_failed"),
    (Screen::Campaign, "state_stale_campaign"),
    (Screen::Segments, "segments_clear"),
    (Screen::Segments, "segments_too_close"),
    (Screen::Segments, "segments_thin"),
    (Screen::Segments, "segments_alone"),
    (Screen::Segments, "state_stale_segments"),
    (Screen::Record, "track_record_scored"),
    (Screen::Record, "track_record_empty"),
    (Screen::Record, "state_stale_record"),
    (Screen::Data, "readiness_early"),
    (Screen::Data, "state_stale_data"),
];

#[test]
fn every_screen_state_renders_to_a_plain_text_snapshot() {
    for (screen, fixture) in CASES {
        let mut session = Session::running();
        session.show(*screen, fixture);
        for (width, height) in [(80, 24), (110, 24), (120, 36), (200, 50)] {
            let path = session.snapshot(&format!("{fixture}_{width}x{height}"), width, height);
            let text = std::fs::read_to_string(path).expect("snapshot");
            assert!(text.contains("adperf"), "{fixture}\n{text}");
            assert!(text.contains("quit"), "{fixture}\n{text}");
        }
    }
}

#[test]
fn the_plain_theme_lays_the_same_text_out_as_the_teal_one() {
    let render = |theme: Theme| {
        let mut session = Session::running();
        session.model.theme = theme;
        session.load(Screen::Overview, "home_ready");
        session.screen(120, 36)
    };
    assert_eq!(render(Theme::plain()), render(Theme::teal()));
}
