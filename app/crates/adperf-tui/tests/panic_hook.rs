use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, Ordering};

use adperf_tui::edge::mouse_off_on_panic;

static ORDER: Mutex<Vec<&'static str>> = Mutex::new(Vec::new());
static RESTORED: AtomicBool = AtomicBool::new(false);

#[test]
fn a_panic_turns_mouse_capture_off_before_the_earlier_hook_restores_the_terminal() {
    std::panic::set_hook(Box::new(|_| {
        RESTORED.store(true, Ordering::SeqCst);
        ORDER.lock().expect("order").push("restore");
    }));
    mouse_off_on_panic(|| ORDER.lock().expect("order").push("mouse off"));
    let caught = std::panic::catch_unwind(|| panic!("boom"));
    let _ = std::panic::take_hook();
    assert!(caught.is_err());
    assert!(RESTORED.load(Ordering::SeqCst));
    assert_eq!(*ORDER.lock().expect("order"), ["mouse off", "restore"]);
}
