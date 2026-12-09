use super::*;

fn held(id: &str) -> Entry {
    Entry {
        id: HandleId(id.to_owned()),
        file: ExportFile {
            path: PathBuf::new(),
            name: String::new(),
        },
        previewed: None,
        generation: Generation::default(),
    }
}

fn reply(n: u8) -> String {
    char::from(b'a' + n).to_string()
}

#[kani::proof]
#[kani::unwind(8)]
fn a_preview_reply_is_kept_only_for_the_newest_request_on_its_handle() {
    let mut entry = held("a");
    let mut newest = Generation::default();
    let mut kept: Option<(Generation, u8)> = None;
    for _ in 0..4 {
        if kani::any() {
            kani::assume(entry.generation.0 < 3);
            newest = entry.reissue();
            kept = None;
        } else {
            let generation = Generation(kani::any());
            let n: u8 = kani::any();
            kani::assume(n < 3);
            entry.accept(generation, reply(n));
            if newest == generation {
                kept = Some((generation, n));
            }
        }
        match (&entry.previewed, kept) {
            (None, None) => {}
            (Some(held), Some((generation, n))) => {
                assert_eq!(*held, reply(n));
                assert_eq!(generation, newest);
            }
            _ => panic!("a reply is kept exactly when it answered the newest request"),
        }
    }
}

#[kani::proof]
#[kani::unwind(8)]
fn a_preview_reply_never_reaches_another_handle() {
    let mut uploads = Uploads {
        issued: 0,
        entries: vec![held("a"), held("b")],
    };
    let first = uploads.entries[0].generation;
    let second = uploads.entries[1].generation;
    let id = HandleId(if kani::any() { "a" } else { "b" }.to_owned());
    let generation = Generation(kani::any());
    uploads.previewed(&id, generation, "x".to_owned());
    for entry in &uploads.entries {
        let current = if entry.id.0 == "a" { first } else { second };
        let addressed = entry.id == id && generation == current;
        assert_eq!(entry.previewed.is_some(), addressed);
    }
}

#[kani::proof]
#[kani::unwind(8)]
fn a_commit_needs_a_reply_for_the_newest_request() {
    let mut uploads = Uploads {
        issued: 0,
        entries: vec![held("a")],
    };
    let id = HandleId("a".to_owned());
    let current = uploads.entries[0].reissue();
    let late = Generation(kani::any());
    uploads.previewed(&id, late, "x".to_owned());
    assert_eq!(uploads.commit_body(&id).is_ok(), late == current);
    if late != current {
        assert_eq!(uploads.commit_body(&id), Err(HandleError::NotPreviewed));
    }
}
