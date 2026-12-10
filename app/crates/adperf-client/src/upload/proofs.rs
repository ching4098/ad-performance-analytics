use super::*;

fn held(id: &str, start: u64) -> Entry {
    Entry {
        id: HandleId(id.to_owned()),
        file: ExportFile {
            path: PathBuf::new(),
            name: String::new(),
        },
        previewed: None,
        generation: Generation(start),
    }
}

fn reply(n: u8) -> String {
    char::from(b'a' + n).to_string()
}

fn any_start() -> u64 {
    let start: u64 = kani::any();
    kani::assume(start < u64::MAX - 8);
    start
}

#[kani::proof]
#[kani::unwind(8)]
fn a_preview_reply_is_kept_only_for_the_newest_request_on_its_handle() {
    let start = any_start();
    let mut entry = held("a", start);
    let mut reissued: u64 = 0;
    let mut kept: Option<u8> = None;
    for _ in 0..4 {
        if kani::any() {
            let before = entry.generation;
            let returned = entry.reissue();
            reissued += 1;
            assert_eq!(returned, Generation(start + reissued));
            assert_ne!(returned, before);
            assert_eq!(entry.generation, returned);
            kept = None;
        } else {
            let generation = Generation(kani::any());
            let n: u8 = kani::any();
            kani::assume(n < 3);
            entry.accept(generation, reply(n));
            if generation == Generation(start + reissued) {
                kept = Some(n);
            }
        }
        match (&entry.previewed, kept) {
            (None, None) => {}
            (Some(held), Some(n)) => assert_eq!(*held, reply(n)),
            _ => panic!("a reply is kept exactly when it answered the newest request"),
        }
    }
}

#[kani::proof]
#[kani::unwind(8)]
fn a_reissue_drops_the_held_preview_and_refuses_the_reply_to_the_request_before_it() {
    let start = any_start();
    let mut uploads = Uploads {
        issued: 0,
        entries: vec![held("a", start)],
    };
    let id = HandleId("a".to_owned());
    uploads.previewed(&id, Generation(start), "old".to_owned());
    assert_eq!(uploads.entries[0].previewed.as_deref(), Some("old"));
    uploads.entries[0].reissue();
    assert!(uploads.entries[0].previewed.is_none());
    uploads.previewed(&id, Generation(start), "late".to_owned());
    assert!(uploads.entries[0].previewed.is_none());
    let late = Generation(kani::any());
    uploads.previewed(&id, late, "x".to_owned());
    assert_eq!(
        uploads.entries[0].previewed.is_some(),
        late == Generation(start + 1)
    );
}

#[kani::proof]
#[kani::unwind(8)]
fn a_preview_reply_reaches_only_its_own_handle_at_that_handles_generation() {
    let a_times: u64 = kani::any();
    let b_times: u64 = kani::any();
    kani::assume(a_times <= 2 && b_times <= 2);
    let mut uploads = Uploads {
        issued: 0,
        entries: vec![held("a", 0), held("b", 0)],
    };
    for _ in 0..a_times {
        uploads.entries[0].reissue();
    }
    for _ in 0..b_times {
        uploads.entries[1].reissue();
    }
    let to_a: bool = kani::any();
    let id = HandleId(if to_a { "a" } else { "b" }.to_owned());
    let generation = Generation(kani::any());
    uploads.previewed(&id, generation, "x".to_owned());
    let a_wanted = to_a && generation == Generation(a_times);
    let b_wanted = !to_a && generation == Generation(b_times);
    assert_eq!(uploads.entries[0].previewed.is_some(), a_wanted);
    assert_eq!(uploads.entries[1].previewed.is_some(), b_wanted);
}
