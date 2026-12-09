use super::*;

fn reading(handle: &str, issued: Option<Generation>) -> Upload {
    Upload {
        stage: Stage::Reading {
            chosen: Chosen {
                handle: HandleId::proving(handle),
                name: String::new(),
            },
            issued,
        },
    }
}

fn previewed(handle: &str, generation: Generation) -> UploadMsg {
    UploadMsg::Previewed {
        handle: HandleId::proving(handle),
        generation,
        load: Box::new(Load::Broken(String::new())),
    }
}

#[kani::proof]
#[kani::unwind(4)]
fn a_preview_reply_moves_the_sheet_only_for_the_current_handle_and_generation() {
    let issued = if kani::any() {
        Some(Generation::proving(kani::any()))
    } else {
        None
    };
    let mut upload = reading("a", issued);
    let handle = if kani::any() { "a" } else { "b" };
    let generation = Generation::proving(kani::any());
    let mut effects = Vec::new();
    upload.on(previewed(handle, generation), &mut effects);
    let moved = !matches!(upload.stage, Stage::Reading { .. });
    assert_eq!(moved, handle == "a" && issued == Some(generation));
    assert!(effects.is_empty());
}

#[kani::proof]
#[kani::unwind(4)]
fn a_preview_reply_cannot_move_a_sheet_that_is_not_waiting_for_one() {
    let generation = Generation::proving(kani::any());
    let mut upload = if kani::any() {
        Upload::new()
    } else {
        Upload {
            stage: Stage::Sending,
        }
    };
    let mut effects = Vec::new();
    upload.on(previewed("a", generation), &mut effects);
    assert!(matches!(upload.stage, Stage::Path { .. } | Stage::Sending));
    assert!(effects.is_empty());
}
