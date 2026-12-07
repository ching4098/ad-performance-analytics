use std::time::Duration;

use crate::keymap::{self, Action};
use crate::model::{Answer, Effect, Hit, Load, Model, Msg, Overlay, Screen, ServiceState};
use crate::view;
use adperf_client::startup::Step;
use crossterm::event::{MouseButton, MouseEvent, MouseEventKind};

pub const RECHECK: Duration = Duration::from_secs(1);

pub fn update(mut model: Model, msg: Msg) -> (Model, Vec<Effect>) {
    let mut effects = Vec::new();
    match msg {
        Msg::Tick => model.step(),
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
        Msg::Resize(width, height) => model.size = (width, height),
        Msg::Mouse(event) => mouse(&mut model, event, &mut effects),
        Msg::Key(event) => {
            model.hover = None;
            model.note = None;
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
    let (screen, working, fresh) = match answer {
        Answer::Overview(load) => {
            let working = load.is_working();
            let fresh = is_fresh(&model.overview.load, &load);
            model.overview.load = load;
            model.overview.asked = false;
            (Screen::Overview, working, fresh)
        }
        Answer::Brief(load) => {
            let working = load.is_working();
            let fresh = is_fresh(&model.brief.load, &load);
            model.brief.load = load;
            model.brief.asked = false;
            (Screen::Brief, working, fresh)
        }
    };
    if fresh {
        model.start_grow(screen);
    }
    clamp(model, screen);
    if working {
        effects.push(Effect::Fetch {
            screen,
            after: Some(RECHECK),
        });
    }
}

fn is_fresh<T>(old: &Load<T>, new: &Load<T>) -> bool {
    new.answer().is_some() && !(old.stale_job().is_some() && new.stale_job().is_some())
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
            if screen != model.screen {
                model.start_sweep();
            }
            model.screen = screen;
            model.focus = screen.list();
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

fn mouse(model: &mut Model, event: MouseEvent, effects: &mut Vec<Effect>) {
    match event.kind {
        MouseEventKind::Moved | MouseEventKind::Drag(_) => {
            model.hover = view::hit(model, event.column, event.row);
        }
        MouseEventKind::Down(MouseButton::Left) => {
            let hit = view::hit(model, event.column, event.row);
            model.hover = hit;
            if !matches!(hit, Some(Hit::Tile(_))) {
                model.note = None;
            }
            match hit {
                Some(Hit::Tab(screen)) => act(model, Action::Go(screen), effects),
                Some(Hit::Chip(action)) => act(model, action, effects),
                Some(Hit::Tile(tile)) => model.note = Some(tile),
                Some(Hit::Row(index)) => {
                    model.focus = model.screen.list();
                    move_cursor(model, |_, last| index.min(last));
                }
                Some(Hit::Panel(panel)) => model.focus = panel,
                Some(Hit::Head) | None => {}
            }
        }
        MouseEventKind::ScrollUp if model.focus.is_list() => act(model, Action::Up, effects),
        MouseEventKind::ScrollDown if model.focus.is_list() => act(model, Action::Down, effects),
        _ => {}
    }
}
