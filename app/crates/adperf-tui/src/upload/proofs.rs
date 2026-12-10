use adperf_client::contract::{Say, UploadPreviewLevel};

use super::*;

fn chosen(handle: &str) -> Chosen {
    Chosen {
        handle: HandleId::proving(handle),
        name: String::new(),
    }
}

fn say(text: &str) -> Say {
    Say {
        code: String::new(),
        text: text.to_owned(),
    }
}

fn preview(upload_id: &str) -> UploadPreview {
    UploadPreview {
        already_loaded: false,
        blocked: false,
        breakdown: Vec::new(),
        file: String::new(),
        first_day: Default::default(),
        ignored_headers: Vec::new(),
        known_at: Default::default(),
        last_day: Default::default(),
        level: UploadPreviewLevel::Ok,
        matched: Vec::new(),
        next_steps: Vec::new(),
        platform: String::new(),
        platform_choices: Vec::new(),
        platform_detected: false,
        quality: Vec::new(),
        rows: 0,
        say: say(upload_id),
        upload_id: upload_id.to_owned(),
    }
}

#[derive(Clone, Copy, PartialEq, Eq, kani::Arbitrary)]
enum Kind {
    Loading,
    Ready,
    Refused,
    Broken,
}

fn load(kind: Kind) -> Load<EnvelopeUploadPreview> {
    match kind {
        Kind::Loading => Load::Loading,
        Kind::Ready => Load::Ready(EnvelopeUploadPreview {
            as_of: Default::default(),
            command: String::new(),
            contract: String::new(),
            data: preview("late"),
        }),
        Kind::Refused => Load::Refused(say("late")),
        Kind::Broken => Load::Broken("late".to_owned()),
    }
}

fn previewed(handle: &str, generation: Generation, kind: Kind) -> UploadMsg {
    UploadMsg::Previewed {
        handle: HandleId::proving(handle),
        generation,
        load: Box::new(load(kind)),
    }
}

#[derive(Clone, Copy, PartialEq, Eq, kani::Arbitrary)]
enum Waiting {
    Path,
    Review,
    Stuck,
    Sending,
}

fn not_waiting(which: Waiting) -> Upload {
    let stage = match which {
        Waiting::Path => return Upload::new(),
        Waiting::Review => Stage::Review {
            chosen: chosen("a"),
            preview: Box::new(preview("held")),
            focus: Choice::Go,
            note: Some(MAPPING_NOTE),
        },
        Waiting::Stuck => Stage::Stuck {
            chosen: chosen("a"),
            text: "held".to_owned(),
        },
        Waiting::Sending => Stage::Sending,
    };
    Upload { stage }
}

fn same_stage(upload: &Upload, which: Waiting) -> bool {
    match (&upload.stage, which) {
        (Stage::Path { .. }, Waiting::Path) | (Stage::Sending, Waiting::Sending) => true,
        (
            Stage::Review {
                chosen,
                preview,
                focus,
                note,
            },
            Waiting::Review,
        ) => {
            chosen.handle == HandleId::proving("a")
                && preview.upload_id == "held"
                && *focus == Choice::Go
                && *note == Some(MAPPING_NOTE)
        }
        (Stage::Stuck { chosen, text }, Waiting::Stuck) => {
            chosen.handle == HandleId::proving("a") && text == "held"
        }
        _ => false,
    }
}

#[kani::proof]
#[kani::unwind(8)]
fn a_preview_reply_moves_the_sheet_only_for_the_current_handle_and_generation() {
    let issued = if kani::any() {
        Some(Generation::proving(kani::any()))
    } else {
        None
    };
    let mut upload = Upload {
        stage: Stage::Reading {
            chosen: chosen("a"),
            issued,
        },
    };
    let handle = if kani::any() { "a" } else { "b" };
    let generation = Generation::proving(kani::any());
    let kind: Kind = kani::any();
    let mut effects = Vec::new();
    upload.on(previewed(handle, generation, kind), &mut effects);
    let matched = handle == "a" && issued == Some(generation);
    match &upload.stage {
        Stage::Reading {
            chosen,
            issued: now,
        } => {
            assert!(!matched);
            assert!(chosen.handle == HandleId::proving("a"));
            assert_eq!(*now, issued);
        }
        Stage::Review {
            chosen,
            preview,
            focus,
            ..
        } => {
            assert!(matched && kind == Kind::Ready);
            assert!(chosen.handle == HandleId::proving("a"));
            assert_eq!(preview.upload_id, "late");
            assert_eq!(*focus, Choice::Safe);
        }
        Stage::Stuck { chosen, text } => {
            assert!(matched && kind != Kind::Ready);
            assert!(chosen.handle == HandleId::proving("a"));
            assert_eq!(text == "late", kind != Kind::Loading);
        }
        _ => panic!("a preview reply only keeps the sheet reading or moves it to review or stuck"),
    }
    assert!(effects.is_empty());
}

#[kani::proof]
#[kani::unwind(8)]
fn a_preview_reply_cannot_move_a_sheet_that_is_not_waiting_for_one() {
    let which: Waiting = kani::any();
    let mut upload = not_waiting(which);
    let generation = Generation::proving(kani::any());
    let kind: Kind = kani::any();
    let mut effects = Vec::new();
    upload.on(previewed("a", generation, kind), &mut effects);
    assert!(same_stage(&upload, which));
    assert!(effects.is_empty());
}
