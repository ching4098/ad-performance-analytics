use super::*;

fn any_verdict() -> Verdict {
    if kani::any() {
        Verdict::Approved
    } else {
        Verdict::Rejected
    }
}

fn any_confirm() -> Confirm {
    let mut confirm = Confirm::new("r-1".to_owned(), any_verdict(), String::new());
    confirm.focus = kani::any();
    confirm.sending = kani::any();
    if kani::any() {
        confirm.problem = Some("no answer".to_owned());
    }
    confirm
}

#[kani::proof]
#[kani::unwind(12)]
fn any_action_sends_a_decision_only_when_none_is_in_flight_and_then_marks_one() {
    let mut confirm = any_confirm();
    let was_sending = confirm.sending;
    let problem_before = confirm.problem.clone();
    let action: Action = kani::any();
    let mut effects = Vec::new();
    let exit = confirm.act(action, &mut effects);
    assert!(effects.len() <= 1);
    let sent = matches!(effects.first(), Some(Effect::Decide { .. }));
    assert_eq!(sent, !effects.is_empty());
    assert_eq!(sent, exit == Exit::Sent);
    if was_sending {
        assert!(!sent);
        assert!(confirm.sending);
        assert_eq!(exit, Exit::Stay);
    }
    if sent {
        assert!(confirm.sending);
        assert!(confirm.problem.is_none());
    } else {
        assert_eq!(confirm.sending, was_sending);
        assert_eq!(confirm.problem, problem_before);
    }
    if let Some(Effect::Decide { id, verdict }) = effects.first() {
        assert_eq!(id, "r-1");
        assert_eq!(*verdict, confirm.verdict);
    }
}

#[kani::proof]
#[kani::unwind(12)]
fn a_decision_is_sent_only_by_accepting_the_go_choice() {
    let mut confirm = any_confirm();
    let focus = confirm.focus;
    let was_sending = confirm.sending;
    let action: Action = kani::any();
    let mut effects = Vec::new();
    let exit = confirm.act(action, &mut effects);
    let wanted = !was_sending && action == Action::Accept && focus == Choice::Go;
    assert_eq!(exit == Exit::Sent, wanted);
}

#[kani::proof]
#[kani::unwind(3)]
fn a_confirm_defaults_to_the_safe_choice_and_never_sends_from_it() {
    let mut confirm = Confirm::new(String::new(), any_verdict(), String::new());
    let mut effects = Vec::new();
    let exit = confirm.act(Action::Accept, &mut effects);
    assert_eq!(exit, Exit::Close);
    assert!(effects.is_empty());
    assert!(!confirm.sending);
}
