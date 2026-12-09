use super::*;

const ACTIONS: [Action; 4] = [Action::Flip, Action::Accept, Action::Cancel, Action::Up];

fn decisions(effects: &[Effect]) -> usize {
    effects
        .iter()
        .filter(|effect| matches!(effect, Effect::Decide { .. }))
        .count()
}

#[kani::proof]
#[kani::unwind(6)]
fn a_confirm_sends_at_most_one_decision_until_the_service_answers() {
    let verdict = if kani::any() {
        Verdict::Approved
    } else {
        Verdict::Rejected
    };
    let mut confirm = Confirm::new("r-1".to_owned(), verdict, String::new());
    let mut effects = Vec::new();
    let mut sent = 0;
    let mut answered = 0;
    for _ in 0..4 {
        if kani::any() && confirm.sending {
            confirm.sending = false;
            confirm.problem = Some(String::new());
            answered += 1;
        } else {
            let pick: u8 = kani::any();
            kani::assume(usize::from(pick) < ACTIONS.len());
            let action = ACTIONS[usize::from(pick)];
            let exit = confirm.act(action, &mut effects);
            if confirm.sending {
                assert!(matches!(exit, Exit::Stay | Exit::Sent));
            }
        }
        sent = decisions(&effects);
        assert!(sent - answered <= 1);
        assert_eq!(confirm.sending, sent - answered == 1);
    }
    assert!(sent <= answered + 1);
}

#[kani::proof]
#[kani::unwind(4)]
fn a_confirm_defaults_to_the_safe_choice_and_never_sends_from_it() {
    let verdict = if kani::any() {
        Verdict::Approved
    } else {
        Verdict::Rejected
    };
    let mut confirm = Confirm::new("r-1".to_owned(), verdict, String::new());
    let mut effects = Vec::new();
    let exit = confirm.act(Action::Accept, &mut effects);
    assert_eq!(exit, Exit::Close);
    assert!(effects.is_empty());
    assert!(!confirm.sending);
}
