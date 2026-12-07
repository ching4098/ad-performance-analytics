use std::time::Duration;

use crate::keymap::{self, Action};
use crate::model::{Answer, Effect, Model, Msg, Overlay, Screen, ServiceState};
use adperf_client::startup::Step;

pub const RECHECK: Duration = Duration::from_secs(1);

pub fn update(mut model: Model, msg: Msg) -> (Model, Vec<Effect>) {
    let mut effects = Vec::new();
    match msg {
        Msg::Tick => model.tick = model.tick.wrapping_add(1),
        Msg::Service(state) => {
            model.service = state;
            if model.is_running() {
                for screen in Screen::ALL {
                    if model.is_loading(screen)
                        && (screen == Screen::Overview || screen == model.screen)
                        && model.ask(screen)
                    {
                        effects.push(fetch(screen));
                    }
                }
            }
        }
        Msg::Answer(answer) => take(&mut model, answer, &mut effects),
        Msg::Key(event) => {
            if let Some(action) = keymap::resolve(&event, model.screen) {
                act(&mut model, action, &mut effects);
            }
        }
    }
    (model, effects)
}

fn fetch(screen: Screen) -> Effect {
    Effect::Fetch {
        screen,
        after: None,
    }
}

fn take(model: &mut Model, answer: Answer, effects: &mut Vec<Effect>) {
    let (screen, working) = match answer {
        Answer::Overview(load) => {
            let working = load.is_working();
            model.overview.load = load;
            model.overview.asked = false;
            (Screen::Overview, working)
        }
        Answer::Brief(load) => {
            let working = load.is_working();
            model.brief.load = load;
            model.brief.asked = false;
            (Screen::Brief, working)
        }
    };
    clamp(model, screen);
    if working {
        effects.push(Effect::Fetch {
            screen,
            after: Some(RECHECK),
        });
    }
}

fn clamp(model: &mut Model, screen: Screen) {
    let last = model.rows(screen).saturating_sub(1);
    let cursor = match screen {
        Screen::Overview => &mut model.overview.cursor,
        Screen::Brief => &mut model.brief.cursor,
    };
    *cursor = (*cursor).min(last);
}

fn act(model: &mut Model, action: Action, effects: &mut Vec<Effect>) {
    if model.overlay.is_some() {
        match action {
            Action::Back | Action::Help | Action::Quit => model.overlay = None,
            Action::ForceQuit => model.quit = true,
            _ => {}
        }
        return;
    }
    match action {
        Action::Quit | Action::ForceQuit => model.quit = true,
        Action::Back => {}
        Action::Help => model.overlay = Some(Overlay::Help),
        Action::Go(screen) => {
            model.screen = screen;
            if model.is_running() && model.is_loading(screen) && model.ask(screen) {
                effects.push(fetch(screen));
            }
        }
        Action::Refresh => match model.service {
            ServiceState::Failed(_) => {
                model.service = ServiceState::Starting(Step::Looking);
                effects.push(Effect::StartService);
            }
            ServiceState::Running { .. } if !model.is_awaiting(model.screen) => {
                effects.push(fetch(model.screen))
            }
            ServiceState::Running { .. } => {}
            ServiceState::Starting(_) => {}
        },
        Action::Up => move_cursor(model, |cursor, _| cursor.saturating_sub(1)),
        Action::Down => move_cursor(model, |cursor, last| (cursor + 1).min(last)),
        Action::First => move_cursor(model, |_, _| 0),
        Action::Last => move_cursor(model, |_, last| last),
    }
}

fn move_cursor(model: &mut Model, to: impl Fn(usize, usize) -> usize) {
    let last = model.rows(model.screen).saturating_sub(1);
    let cursor = match model.screen {
        Screen::Overview => &mut model.overview.cursor,
        Screen::Brief => &mut model.brief.cursor,
    };
    *cursor = to(*cursor, last);
}
