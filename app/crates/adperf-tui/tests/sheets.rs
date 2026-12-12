mod common;

use std::path::PathBuf;

use adperf_client::contract::{PickVerdict, Say};
use adperf_client::route::Verdict;
use adperf_client::service::Reply;
use adperf_client::upload::{
    Chosen, Generation, Overrides, Rejection, UploadPlatform, Uploads, validate,
};
use adperf_tui::confirm::Confirm;
use adperf_tui::keymap::Action;
use adperf_tui::model::{Effect, Load, Msg, Screen, ServiceState};
use adperf_tui::reading;
use adperf_tui::sheet::{Exit, Purpose, Sheet};
use adperf_tui::theme::Theme;
use adperf_tui::upload::{Stage, UploadMsg};
use common::*;
use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
use ratatui::style::{Color, Modifier};

const NARROW: (u16, u16) = (80, 24);
const WIDE: (u16, u16) = (120, 36);

fn at(size: (u16, u16)) -> Session {
    let mut session = Session::running();
    session.send(Msg::Resize(size.0, size.1));
    session.model.motion.on = false;
    session
}

fn brief(size: (u16, u16)) -> Session {
    let mut session = at(size);
    session.show(Screen::Brief, "brief_ready");
    session.effects.clear();
    session
}

fn squeezed(session: &Session) -> String {
    let (w, h) = session.model.size;
    session
        .lines(w, h)
        .join(" ")
        .replace(['│', '|'], " ")
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

fn taken(session: &mut Session) -> Vec<Effect> {
    std::mem::take(&mut session.effects)
}

fn decides(effects: &[Effect]) -> usize {
    effects
        .iter()
        .filter(|e| matches!(e, Effect::Decide { .. }))
        .count()
}

fn commits(effects: &[Effect]) -> usize {
    effects
        .iter()
        .filter(|e| matches!(e, Effect::Commit { .. }))
        .count()
}

fn first_pick(session: &Session) -> (String, String) {
    let envelope = session.model.brief.load.answer().expect("brief");
    let pick = &envelope.data.items[0];
    (pick.recommendation_id.clone(), pick.say.text.clone())
}

fn unknown_recommendation() -> Reply {
    Reply {
        status: 404,
        body: serde_json::json!({
            "contract": "1.15.0",
            "command": "decision",
            "as_of": "2026-01-09",
            "data": {
                "code": "input.unknown_recommendation",
                "text": "That recommendation is not on file.",
                "kind": "unknown_recommendation",
                "field": "id",
                "next_steps": [{"label": "List the recommendations", "command": "adperf brief"}]
            }
        }),
    }
}

fn stray_keys() -> [KeyCode; 8] {
    [
        KeyCode::Enter,
        KeyCode::Char('a'),
        KeyCode::Char('x'),
        KeyCode::Char('y'),
        KeyCode::Char('q'),
        KeyCode::Char(' '),
        KeyCode::Down,
        KeyCode::Char('j'),
    ]
}

mod decision {
    use super::*;

    #[test]
    fn esc_after_sending_keeps_the_sheet_until_the_service_answers() {
        let mut session = brief(WIDE);
        session.keys("a");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        assert_eq!(decides(&taken(&mut session)), 1);
        session.key(KeyCode::Esc);
        assert!(matches!(session.model.sheet, Some(Sheet::Decide(_))));
        assert!(squeezed(&session).contains("recording it"));
    }

    #[test]
    fn a_opens_a_confirm_sheet_naming_the_advice_and_what_the_decision_does() {
        for size in [NARROW, WIDE] {
            let mut session = brief(size);
            let (id, say) = first_pick(&session);
            session.keys("a");
            assert!(matches!(session.model.sheet, Some(Sheet::Decide(_))));
            let text = squeezed(&session);
            assert!(text.contains(&format!("Approve {id}?")), "{text}");
            assert!(text.contains(
                "Records your decision. It changes nothing in an ad account, and it cannot be undone yet."
            ));
            assert!(text.contains(say.split_whitespace().next().expect("word")));
            assert!(text.contains("[ Cancel ]") && text.contains("Approve"));
            assert_eq!(decides(&taken(&mut session)), 0);
        }
    }

    #[test]
    fn x_opens_the_reject_sheet() {
        let mut session = brief(WIDE);
        session.keys("x");
        let text = squeezed(&session);
        assert!(text.contains("Reject r-"), "{text}");
        assert!(text.contains("[ Cancel ]"));
    }

    #[test]
    fn no_single_stray_key_can_record_a_decision() {
        for open in ["a", "x"] {
            for stray in stray_keys() {
                let mut session = brief(NARROW);
                session.keys(open);
                session.key(stray);
                assert_eq!(decides(&taken(&mut session)), 0, "{open} then {stray:?}");
                assert!(!session.model.quit);
            }
        }
    }

    #[test]
    fn enter_on_the_default_choice_only_closes_the_sheet() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.key(KeyCode::Enter);
        assert!(session.model.sheet.is_none());
        assert_eq!(decides(&taken(&mut session)), 0);
    }

    #[test]
    fn a_move_to_the_verdict_and_then_enter_sends_exactly_one_decision() {
        for (open, verdict, move_key) in [
            ("a", Verdict::Approved, KeyCode::Tab),
            ("x", Verdict::Rejected, KeyCode::Right),
            ("a", Verdict::Approved, KeyCode::Left),
        ] {
            let mut session = brief(NARROW);
            let (id, _) = first_pick(&session);
            session.keys(open);
            session.key(move_key);
            session.key(KeyCode::Enter);
            session.key(KeyCode::Enter);
            let effects = taken(&mut session);
            assert_eq!(effects, [Effect::Decide { id, verdict }]);
            assert!(squeezed(&session).contains("recording it"));
        }
    }

    #[test]
    fn moving_twice_returns_to_cancel_and_esc_cancels_from_either_choice() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        assert!(session.model.sheet.is_none());
        session.keys("x");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Esc);
        assert!(session.model.sheet.is_none());
        assert_eq!(decides(&taken(&mut session)), 0);
    }

    #[test]
    fn the_keys_of_the_screen_beneath_are_not_live_while_the_sheet_is_open() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.keys("123u?");
        assert_eq!(session.model.screen, Screen::Brief);
        assert!(session.model.overlay.is_none());
        assert!(matches!(session.model.sheet, Some(Sheet::Decide(_))));
        let before = session.model.brief.cursor;
        session.key(KeyCode::Down);
        session.keys("jG");
        assert_eq!(session.model.brief.cursor, before);
    }

    #[test]
    fn a_click_on_the_screen_beneath_does_nothing_while_the_sheet_is_open() {
        let mut session = brief(WIDE);
        session.keys("a");
        let (x, y) = session.find("1 overview");
        session.click(x, y);
        assert_eq!(session.model.screen, Screen::Brief);
        assert!(session.model.sheet.is_some());
    }

    #[test]
    fn the_footer_of_a_sheet_offers_only_the_sheets_keys_and_a_click_on_one_acts() {
        let mut session = brief(WIDE);
        session.keys("a");
        let lines = session.lines(WIDE.0, WIDE.1);
        let footer = lines.last().expect("footer");
        assert!(
            footer.contains("Esc  cancel") && footer.contains("Enter  do it"),
            "{footer}"
        );
        assert!(!footer.contains("quit") && !footer.contains("down"));
        let (x, y) = session.find("Esc  cancel");
        session.click(x, y);
        assert!(session.model.sheet.is_none());
    }

    #[test]
    fn the_recorded_answer_closes_the_sheet_says_what_was_recorded_and_reads_again() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        session.effects.clear();
        let decided = reading::decision(reply("decision_approved"));
        session.send(Msg::Decided(Box::new(decided)));
        assert!(session.model.sheet.is_none());
        let notice = session.model.notice.clone().expect("notice");
        assert!(
            notice.starts_with("Approved: For \"C4\", favour device mobile"),
            "{notice}"
        );
        let fetched: Vec<_> = taken(&mut session)
            .into_iter()
            .filter_map(|e| match e {
                Effect::Fetch { screen, .. } => Some(screen),
                _ => None,
            })
            .collect();
        assert!(fetched.contains(&Screen::Brief) && fetched.contains(&Screen::Overview));
        assert!(
            session
                .lines(NARROW.0, NARROW.1)
                .iter()
                .any(|l| l.contains("Approved: For"))
        );
        session.keys("j");
        assert!(session.model.notice.is_none());
    }

    #[test]
    fn a_repeat_answer_says_already_recorded_and_changes_nothing_else() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        session.send(Msg::Decided(Box::new(reading::decision(reply(
            "decision_already_recorded",
        )))));
        assert!(session.model.sheet.is_none());
        assert_eq!(
            session.model.notice.as_deref(),
            Some("Already approved: nothing changed.")
        );
    }

    #[test]
    fn a_queued_repeat_decision_polls_then_says_already_recorded_and_changes_nothing_else() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        session.effects.clear();
        let repeat = fixture("decision_already_recorded");
        let say = serde_json::json!({
            "code": "decision.already_recorded",
            "text": "Already approved: nothing changed.",
        });
        let mut queued = fixture("upload_commit_queued");
        queued["data"]["kind"] = "decide".into();
        session.send(Msg::Decided(Box::new(reading::decision(Reply {
            status: 202,
            body: queued,
        }))));
        assert!(session.model.sheet.is_none());
        assert!(taken(&mut session).iter().any(|e| matches!(
            e,
            Effect::PollJob {
                purpose: Purpose::Decision,
                ..
            }
        )));
        let mut done = fixture("upload_commit_done");
        done["data"]["kind"] = "decide".into();
        done["data"]["say"] = say;
        done["data"]["result"] = repeat;
        session.send(Msg::Job {
            purpose: Purpose::Decision,
            load: Box::new(reading::job(Reply {
                status: 200,
                body: done,
            })),
        });
        assert!(session.model.working.is_none());
        assert_eq!(
            session.model.notice.as_deref(),
            Some("Already approved: nothing changed.")
        );
        assert!(taken(&mut session).iter().any(|e| matches!(
            e,
            Effect::Fetch {
                screen: Screen::Brief,
                ..
            }
        )));
    }

    #[test]
    fn a_refusal_stays_in_the_sheet_in_the_services_words_and_a_retry_is_a_deliberate_enter() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        session.send(Msg::Decided(Box::new(reading::decision(
            unknown_recommendation(),
        ))));
        let Some(Sheet::Decide(confirm)) = &session.model.sheet else {
            panic!("the sheet stays");
        };
        assert!(!confirm.sending);
        assert_eq!(
            confirm.problem.as_deref(),
            Some("That recommendation is not on file.")
        );
        assert!(squeezed(&session).contains("That recommendation is not on file."));
        session.effects.clear();
        session.key(KeyCode::Enter);
        assert_eq!(decides(&taken(&mut session)), 1);
    }

    #[test]
    fn a_queued_decision_shows_as_a_working_job_and_polls_until_done() {
        let mut session = brief(NARROW);
        session.keys("a");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        session.effects.clear();
        let queued = reading::decision(Reply {
            status: 202,
            body: fixture("upload_commit_queued"),
        });
        session.send(Msg::Decided(Box::new(queued)));
        assert!(session.model.sheet.is_none());
        assert!(matches!(
            session.model.working.as_ref().map(|w| w.purpose),
            Some(Purpose::Decision)
        ));
        assert!(taken(&mut session).iter().any(|e| matches!(
            e,
            Effect::PollJob {
                purpose: Purpose::Decision,
                ..
            }
        )));
        assert!(squeezed(&session).contains("Waiting to write the upload."));
        session.send(Msg::Job {
            purpose: Purpose::Decision,
            load: Box::new(reading::job(reply("upload_commit_done"))),
        });
        assert!(session.model.working.is_none());
        assert_eq!(session.model.notice.as_deref(), Some("Wrote 16 rows."));
    }

    #[test]
    fn a_job_for_another_purpose_is_dropped() {
        let mut session = brief(NARROW);
        session.send(Msg::Job {
            purpose: Purpose::Commit,
            load: Box::new(reading::job(reply("upload_commit_done"))),
        });
        assert!(session.model.notice.is_none());
        assert!(session.model.working.is_none());
    }

    #[test]
    fn a_and_x_do_nothing_off_the_brief_and_say_so_for_decided_or_updating_advice() {
        let mut session = at(WIDE);
        session.load(Screen::Overview, "home_ready");
        session.keys("ax");
        assert!(session.model.sheet.is_none());
        let mut session = brief(WIDE);
        if let Load::Ready(envelope) = &mut session.model.brief.load {
            envelope.data.items[0].verdict = PickVerdict::Approved;
        }
        session.keys("x");
        assert!(session.model.sheet.is_none());
        assert_eq!(
            session.model.notice.as_deref(),
            Some("This advice is already approved.")
        );
    }

    #[test]
    fn the_sheet_draws_in_ascii_and_without_colour_at_both_sizes() {
        for size in [NARROW, WIDE] {
            let opened = |theme: Theme, ascii: bool| {
                let mut session = brief(size);
                session.keys("a");
                session.model.theme = theme;
                session.model.ascii = ascii;
                session
            };
            let text = opened(Theme::teal(), true).screen(size.0, size.1);
            assert!(text.is_ascii(), "{text}");
            assert!(text.contains("[ Cancel ]"));
            let plain = opened(Theme::plain(), false);
            let buffer = plain.buffer();
            for y in 0..size.1 {
                for x in 0..size.0 {
                    let cell = buffer[(x, y)].clone();
                    assert_eq!(cell.fg, Color::Reset, "fg {x},{y}");
                    assert_eq!(cell.bg, Color::Reset, "bg {x},{y}");
                }
            }
            let (x, y) = plain.find("[ Cancel ]");
            assert!(plain.cell(x + 2, y).modifier.contains(Modifier::REVERSED));
            assert_eq!(
                plain.screen(size.0, size.1),
                opened(Theme::teal(), false).screen(size.0, size.1)
            );
        }
    }
}

struct Held {
    uploads: Uploads,
    chosen: Chosen,
}

fn held(name: &str) -> Held {
    let source = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures/exports")
        .join(name);
    let source = std::fs::canonicalize(&source).expect("fixture export exists");
    let mut uploads = Uploads::default();
    let chosen = uploads.hold(validate(&source).expect("valid"));
    Held { uploads, chosen }
}

impl Held {
    fn generation(&mut self) -> Generation {
        self.uploads
            .preview_body(
                &self.chosen.handle,
                &Overrides::default(),
                UploadPlatform::Auto,
            )
            .expect("held")
            .generation
    }
}

fn upload_msg(session: &mut Session, msg: UploadMsg) {
    session.send(Msg::Upload(Box::new(msg)));
}

fn issued(session: &mut Session, held: &Held, generation: Generation) {
    upload_msg(
        session,
        UploadMsg::Issued {
            handle: held.chosen.handle.clone(),
            generation,
        },
    );
}

fn previewed(session: &mut Session, held: &Held, generation: Generation, fixture: &str) {
    upload_msg(
        session,
        UploadMsg::Previewed {
            handle: held.chosen.handle.clone(),
            generation,
            load: Box::new(reading::upload_preview(reply(fixture))),
        },
    );
}

fn reading_stage(session: &mut Session, held: &Held, path: &str) {
    session.keys("u");
    session.keys(path);
    session.key(KeyCode::Enter);
    upload_msg(
        session,
        UploadMsg::Chosen {
            path: path.to_owned(),
            result: Ok(held.chosen.clone()),
        },
    );
}

fn reviewed(size: (u16, u16), preview: &str) -> (Session, Held) {
    let mut session = at(size);
    session.load(Screen::Overview, "home_ready");
    let mut held = held("meta-clean.csv");
    reading_stage(&mut session, &held, "meta-clean.csv");
    let generation = held.generation();
    issued(&mut session, &held, generation);
    previewed(&mut session, &held, generation, preview);
    session.effects.clear();
    (session, held)
}

fn stage(session: &Session) -> &Stage {
    match &session.model.sheet {
        Some(Sheet::Upload(upload)) => &upload.stage,
        other => panic!("no upload sheet: {other:?}"),
    }
}

fn polls(effects: &[Effect], purpose: Purpose) -> usize {
    effects
        .iter()
        .filter(|e| matches!(e, Effect::PollJob { purpose: p, .. } if *p == purpose))
        .count()
}

fn refetched(effects: Vec<Effect>) -> Vec<Screen> {
    effects
        .into_iter()
        .filter_map(|e| match e {
            Effect::Fetch { screen, .. } => Some(screen),
            _ => None,
        })
        .collect()
}

mod text_entry {
    use super::*;

    #[test]
    fn u_opens_the_path_prompt_from_any_screen() {
        for key in ["1", "2", "3", "4", "5"] {
            let mut session = at(NARROW);
            session.load(Screen::Overview, "home_ready");
            session.keys(key);
            session.keys("u");
            assert!(matches!(stage(&session), Stage::Path { .. }), "from {key}");
            assert!(
                squeezed(&session).contains("File path (drop a file on the terminal, or type it):")
            );
        }
    }

    #[test]
    fn printable_keys_backspace_and_tab_go_to_the_field_and_not_the_keymap() {
        let mut session = at(NARROW);
        session.load(Screen::Overview, "home_ready");
        session.effects.clear();
        session.keys("u");
        session.keys("q1234uaxjk?:/Gb");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Backspace);
        session.key(KeyCode::Backspace);
        assert_eq!(session.model.screen, Screen::Overview);
        assert!(!session.model.quit);
        assert!(session.model.overlay.is_none());
        let Stage::Path { input, .. } = stage(&session) else {
            panic!("path stage");
        };
        assert_eq!(input.text, "q1234uaxjk?:/");
        assert!(squeezed(&session).contains("> q1234uaxjk?:/"));
        assert!(taken(&mut session).is_empty());
    }

    #[test]
    fn esc_leaves_the_field_and_a_key_then_means_what_the_keymap_says() {
        let mut session = at(NARROW);
        session.load(Screen::Overview, "home_ready");
        session.keys("u");
        session.keys("ab");
        session.key(KeyCode::Esc);
        assert!(session.model.sheet.is_none());
        session.keys("3");
        assert_eq!(session.model.screen, Screen::Changes);
    }

    #[test]
    fn ctrl_c_still_quits_from_the_field_and_ctrl_letters_are_not_typed() {
        let mut session = at(NARROW);
        session.keys("u");
        session.send(Msg::Key(KeyEvent::new(
            KeyCode::Char('r'),
            KeyModifiers::CONTROL,
        )));
        let Stage::Path { input, .. } = stage(&session) else {
            panic!("path stage");
        };
        assert!(input.text.is_empty());
        session.send(Msg::Key(KeyEvent::new(
            KeyCode::Char('c'),
            KeyModifiers::CONTROL,
        )));
        assert!(session.model.quit);
    }

    #[test]
    fn enter_with_nothing_typed_asks_for_nothing_and_with_a_path_asks_to_choose_it() {
        let mut session = at(NARROW);
        session.keys("u");
        session.effects.clear();
        session.key(KeyCode::Enter);
        assert!(taken(&mut session).is_empty());
        session.keys("\"C:\\exports\\meta.csv\"");
        session.key(KeyCode::Enter);
        assert_eq!(
            taken(&mut session),
            [Effect::Choose {
                path: "C:\\exports\\meta.csv".to_owned()
            }]
        );
        assert!(squeezed(&session).contains("looking at the file"));
    }

    #[test]
    fn a_refused_file_says_why_and_the_field_keeps_what_was_typed() {
        let mut session = at(NARROW);
        session.keys("u");
        session.keys("x.xlsx");
        session.key(KeyCode::Enter);
        upload_msg(
            &mut session,
            UploadMsg::Chosen {
                path: "x.xlsx".to_owned(),
                result: Err(Rejection::WrongExtension),
            },
        );
        let text = squeezed(&session);
        assert!(text.contains("Only .csv exports are read."), "{text}");
        assert!(text.contains("> x.xlsx"));
        session.keys("z");
        assert!(!squeezed(&session).contains("Only .csv"));
    }

    #[test]
    fn u_asks_for_nothing_while_the_service_is_not_running() {
        let mut session = Session::running();
        session.send(Msg::Service(ServiceState::Failed(
            adperf_client::startup::Failure::TimedOut {
                waited_secs: 45,
                line: String::new(),
            },
        )));
        session.keys("u");
        assert!(session.model.sheet.is_none());
        assert!(session.model.notice.is_some());
    }

    #[test]
    fn the_empty_state_points_at_u_and_prints_no_command_line() {
        let mut session = at(NARROW);
        session.show(Screen::Overview, "home_no_uploads");
        let text = squeezed(&session);
        assert!(text.contains("u choose an export"), "{text}");
        assert!(!text.contains("adperf ingest"), "{text}");
        session.keys("u");
        assert!(matches!(stage(&session), Stage::Path { .. }));
    }
}

mod flow {
    use super::*;

    #[test]
    fn a_chosen_file_is_previewed_with_the_automatic_platform_and_shown_as_reading() {
        let mut session = at(NARROW);
        let held = held("meta-clean.csv");
        reading_stage(&mut session, &held, "meta-clean.csv");
        assert_eq!(
            taken(&mut session).last(),
            Some(&Effect::Preview {
                handle: held.chosen.handle.clone(),
                platform: UploadPlatform::Auto
            })
        );
        assert!(squeezed(&session).contains("reading meta-clean.csv"));
    }

    #[test]
    fn the_preview_shows_platform_choices_days_mapping_ignored_and_quality() {
        for size in [NARROW, WIDE] {
            let (session, _) = reviewed(size, "upload_preview_warning");
            let text = squeezed(&session);
            assert!(
                text.contains("is this file read the way I meant?"),
                "{text}"
            );
            assert!(text.contains("meta-clean.csv"));
            assert!(text.contains("16 rows"));
            assert!(text.contains("Meta (detected)"), "{text}");
            assert!(
                text.contains("p change: Google Ads, TikTok, Amazon Ads, Generic"),
                "{text}"
            );
            assert!(text.contains("2026-02-23 to 2026-03-02"));
            assert!(text.contains("date=Day"));
            assert!(text.contains("Reach"));
            assert!(
                text.contains("warn: 1 cell(s) in \"Purchases\" were not numbers"),
                "{text}"
            );
            assert!(text.contains("16 rows from 2026-02-23 to 2026-03-02 would be written."));
            assert!(text.contains("[ Reject ]") && text.contains("Upload"));
        }
    }

    #[test]
    fn a_breakdown_the_service_mapped_is_shown() {
        let (session, _) = reviewed(WIDE, "upload_preview_mapped");
        let text = squeezed(&session);
        assert!(text.contains("breakdown x_audience"), "{text}");
        assert!(text.contains("x_audience=Audience"));
    }

    #[test]
    fn focus_starts_on_reject_so_enter_enter_cannot_upload() {
        let (mut session, _) = reviewed(NARROW, "upload_preview_clean");
        session.key(KeyCode::Enter);
        assert!(session.model.sheet.is_none());
        let effects = taken(&mut session);
        assert_eq!(commits(&effects), 0);
        assert!(effects.iter().any(|e| matches!(e, Effect::Release { .. })));
        assert!(session.model.working.is_none());
    }

    #[test]
    fn a_move_then_enter_commits_once_and_the_handle_is_released_after() {
        let (mut session, held) = reviewed(NARROW, "upload_preview_clean");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        let effects = taken(&mut session);
        assert_eq!(
            effects,
            [
                Effect::Commit {
                    handle: held.chosen.handle.clone()
                },
                Effect::Release {
                    handle: held.chosen.handle.clone()
                }
            ]
        );
        session.key(KeyCode::Enter);
        assert!(taken(&mut session).is_empty());
        let text = squeezed(&session);
        assert!(text.contains("3 uploading"), "{text}");
        assert!(text.contains("sending the upload"));
    }

    #[test]
    fn the_commit_job_shows_through_the_computing_handling_and_polls_until_done() {
        let (mut session, _) = reviewed(NARROW, "upload_preview_clean");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        session.effects.clear();
        session.send(Msg::Job {
            purpose: Purpose::Commit,
            load: Box::new(reading::job(Reply {
                status: 202,
                body: fixture("upload_commit_queued"),
            })),
        });
        let text = squeezed(&session);
        assert!(text.contains("Waiting to write the upload."), "{text}");
        assert!(taken(&mut session).iter().any(|e| matches!(
            e,
            Effect::PollJob { purpose: Purpose::Commit, id, .. } if id == "j1"
        )));
        session.send(Msg::Job {
            purpose: Purpose::Commit,
            load: Box::new(reading::job(reply("upload_commit_done"))),
        });
        let text = squeezed(&session);
        assert!(text.contains("Wrote 16 rows."), "{text}");
        assert!(text.contains("Enter overview"));
        let effects = taken(&mut session);
        assert_eq!(polls(&effects, Purpose::Commit), 0);
        assert!(refetched(effects).contains(&Screen::Overview));
        session.key(KeyCode::Enter);
        assert!(session.model.sheet.is_none());
        assert_eq!(session.model.screen, Screen::Overview);
        assert!(session.model.working.is_none());
    }

    #[test]
    fn closing_the_sheet_while_the_job_runs_keeps_it_working_in_the_status_line() {
        let (mut session, _) = reviewed(NARROW, "upload_preview_clean");
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        session.send(Msg::Job {
            purpose: Purpose::Commit,
            load: Box::new(reading::job(Reply {
                status: 202,
                body: fixture("upload_commit_queued"),
            })),
        });
        session.key(KeyCode::Esc);
        assert!(session.model.sheet.is_none());
        assert!(session.model.working.is_some());
        assert!(
            session
                .lines(80, 24)
                .iter()
                .any(|l| l.contains("Waiting to write the upload."))
        );
        session.send(Msg::Job {
            purpose: Purpose::Commit,
            load: Box::new(reading::job(reply("upload_commit_done"))),
        });
        assert!(session.model.working.is_none());
        assert_eq!(session.model.notice.as_deref(), Some("Wrote 16 rows."));
    }

    #[test]
    fn a_blocked_preview_offers_only_reject_and_can_never_be_committed() {
        let (mut session, _) = reviewed(NARROW, "upload_preview_blocked");
        let text = squeezed(&session);
        assert!(
            text.contains("blocked: 32 rows share a day and an ad"),
            "{text}"
        );
        assert!(text.contains("[ Reject ]"));
        assert!(!text.contains("Open overview"));
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        assert!(session.model.sheet.is_none());
        assert_eq!(commits(&taken(&mut session)), 0);
    }

    #[test]
    fn an_already_loaded_file_says_so_and_offers_the_overview_in_place_of_upload() {
        let (mut session, _) = reviewed(WIDE, "upload_preview_already_loaded");
        let text = squeezed(&session);
        assert!(
            text.contains("This file is already loaded. Nothing would be written."),
            "{text}"
        );
        assert!(text.contains("Open overview"));
        session.key(KeyCode::Tab);
        session.key(KeyCode::Enter);
        assert!(session.model.sheet.is_none());
        assert_eq!(session.model.screen, Screen::Overview);
        assert_eq!(commits(&taken(&mut session)), 0);
    }

    #[test]
    fn reject_and_esc_are_client_side_and_send_nothing_to_the_service() {
        for key in [KeyCode::Esc, KeyCode::Enter] {
            let (mut session, held) = reviewed(NARROW, "upload_preview_clean");
            session.key(key);
            assert!(session.model.sheet.is_none());
            assert_eq!(
                taken(&mut session),
                [Effect::Release {
                    handle: held.chosen.handle.clone()
                }]
            );
        }
    }

    #[test]
    fn m_says_a_mapping_is_a_script_command_only_and_changes_nothing() {
        let (mut session, _) = reviewed(NARROW, "upload_preview_clean");
        session.keys("m");
        let text = squeezed(&session);
        assert!(
            text.contains("Editing a mapping is a script command only."),
            "{text}"
        );
        assert!(matches!(stage(&session), Stage::Review { .. }));
        assert!(taken(&mut session).is_empty());
    }

    #[test]
    fn p_previews_again_with_the_next_platform_and_the_new_preview_replaces_the_old() {
        let (mut session, mut held) = reviewed(NARROW, "upload_preview_clean");
        session.keys("p");
        assert_eq!(
            taken(&mut session),
            [Effect::Preview {
                handle: held.chosen.handle.clone(),
                platform: UploadPlatform::Tiktok
            }]
        );
        assert!(matches!(stage(&session), Stage::Reading { .. }));
        let generation = held.generation();
        issued(&mut session, &held, generation);
        previewed(&mut session, &held, generation, "upload_preview_warning");
        assert!(squeezed(&session).contains("warn: 1 cell(s)"));
    }

    #[test]
    fn a_late_preview_for_an_older_path_is_dropped() {
        let mut session = at(NARROW);
        let mut older = held("meta-warning.csv");
        let newer = held("meta-clean.csv");
        reading_stage(&mut session, &older, "meta-warning.csv");
        let stale = older.generation();
        issued(&mut session, &older, stale);
        session.key(KeyCode::Esc);
        assert!(session.model.sheet.is_none());
        reading_stage(&mut session, &newer, "meta-clean.csv");
        previewed(&mut session, &older, stale, "upload_preview_warning");
        assert!(matches!(stage(&session), Stage::Reading { .. }));
        let text = squeezed(&session);
        assert!(text.contains("reading meta-clean.csv"), "{text}");
        assert!(!text.contains("warn: 1 cell(s)"));
    }

    #[test]
    fn a_late_preview_for_an_older_generation_of_the_same_file_is_dropped() {
        let (mut session, mut held) = reviewed(NARROW, "upload_preview_clean");
        let first = held.generation();
        session.keys("p");
        let second = held.generation();
        issued(&mut session, &held, second);
        previewed(&mut session, &held, first, "upload_preview_warning");
        assert!(matches!(stage(&session), Stage::Reading { .. }));
        previewed(&mut session, &held, second, "upload_preview_warning");
        assert!(matches!(stage(&session), Stage::Review { .. }));
    }

    #[test]
    fn a_preview_that_arrives_before_its_generation_was_issued_is_dropped() {
        let mut session = at(NARROW);
        let mut held = held("meta-clean.csv");
        reading_stage(&mut session, &held, "meta-clean.csv");
        let generation = held.generation();
        previewed(&mut session, &held, generation, "upload_preview_clean");
        assert!(matches!(stage(&session), Stage::Reading { .. }));
    }

    #[test]
    fn a_chosen_file_nobody_is_waiting_for_is_released() {
        let mut session = at(NARROW);
        let held = held("meta-clean.csv");
        session.keys("u");
        session.keys("other.csv");
        session.key(KeyCode::Enter);
        session.effects.clear();
        upload_msg(
            &mut session,
            UploadMsg::Chosen {
                path: "meta-clean.csv".to_owned(),
                result: Ok(held.chosen.clone()),
            },
        );
        assert_eq!(
            taken(&mut session),
            [Effect::Release {
                handle: held.chosen.handle.clone()
            }]
        );
        assert!(matches!(stage(&session), Stage::Path { .. }));
        session.key(KeyCode::Esc);
        upload_msg(
            &mut session,
            UploadMsg::Chosen {
                path: "other.csv".to_owned(),
                result: Ok(held.chosen.clone()),
            },
        );
        assert!(matches!(
            taken(&mut session).as_slice(),
            [Effect::Release { .. }]
        ));
    }

    #[test]
    fn a_refused_preview_is_shown_in_the_services_words_and_only_reject_is_offered() {
        let mut session = at(NARROW);
        let mut held = held("meta-clean.csv");
        reading_stage(&mut session, &held, "meta-clean.csv");
        let generation = held.generation();
        issued(&mut session, &held, generation);
        upload_msg(
            &mut session,
            UploadMsg::Previewed {
                handle: held.chosen.handle.clone(),
                generation,
                load: Box::new(Load::Refused(Say {
                    code: "input.binary_file".to_owned(),
                    text:
                        "The file could not be read as text. Export the data as a CSV or text file."
                            .to_owned(),
                })),
            },
        );
        let text = squeezed(&session);
        assert!(
            text.contains("The file could not be read as text."),
            "{text}"
        );
        assert!(text.contains("[ Reject ]") && !text.contains("Upload"));
    }

    #[test]
    fn the_sheet_draws_every_step_in_ascii_and_without_colour_at_both_sizes() {
        for size in [NARROW, WIDE] {
            for preview in [
                "upload_preview_clean",
                "upload_preview_warning",
                "upload_preview_blocked",
                "upload_preview_already_loaded",
            ] {
                let render = |theme: Theme, ascii: bool| {
                    let (mut session, _) = reviewed(size, preview);
                    session.model.theme = theme;
                    session.model.ascii = ascii;
                    session
                };
                let ascii = render(Theme::teal(), true);
                assert!(
                    ascii.screen(size.0, size.1).is_ascii(),
                    "{preview} {size:?}"
                );
                let plain = render(Theme::plain(), false);
                let buffer = plain.buffer();
                for y in 0..size.1 {
                    for x in 0..size.0 {
                        let cell = buffer[(x, y)].clone();
                        assert_eq!(cell.fg, Color::Reset, "{preview} {x},{y}");
                        assert_eq!(cell.bg, Color::Reset, "{preview} {x},{y}");
                    }
                }
                assert_eq!(
                    plain.screen(size.0, size.1),
                    render(Theme::teal(), false).screen(size.0, size.1)
                );
            }
        }
        let mut path = at(NARROW);
        path.keys("u");
        path.model.ascii = true;
        assert!(path.screen(80, 24).is_ascii());
    }

    #[test]
    fn the_preview_fits_inside_the_screen_and_always_keeps_its_buttons() {
        for size in [NARROW, WIDE] {
            for preview in ["upload_preview_blocked", "upload_preview_warning"] {
                let (session, _) = reviewed(size, preview);
                let lines = session.lines(size.0, size.1);
                assert_eq!(lines.len(), size.1 as usize);
                assert!(lines.iter().all(|l| l.chars().count() <= size.0 as usize));
                assert!(lines.iter().any(|l| l.contains("[ Reject ]")));
            }
        }
    }
}

#[test]
fn sending_a_decision_again_clears_the_problem_from_the_last_attempt() {
    let mut confirm = Confirm::new("r-1".to_owned(), Verdict::Approved, String::new());
    confirm.problem = Some("The service did not answer.".to_owned());
    let mut effects = Vec::new();
    assert_eq!(confirm.act(Action::Flip, &mut effects), Exit::Stay);
    assert_eq!(confirm.act(Action::Accept, &mut effects), Exit::Sent);
    assert!(confirm.problem.is_none());
    assert!(confirm.sending);
    assert_eq!(
        effects,
        vec![Effect::Decide {
            id: "r-1".to_owned(),
            verdict: Verdict::Approved,
        }]
    );
}
