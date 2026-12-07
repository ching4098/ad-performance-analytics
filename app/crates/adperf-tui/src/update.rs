use std::time::Duration;

use crate::keymap::{self, Action};
use crate::model::{
    Answer, Effect, Hit, Load, Model, Msg, Overlay, Pane, Screen, ServiceState, on_pane_mut,
};
use crate::shapes;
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
                        effects.push(fetch(&model, screen));
                    }
                }
            }
        }
        Msg::Answer(answer) => take(&mut model, *answer, &mut effects),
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

fn fetch(model: &Model, screen: Screen) -> Effect {
    Effect::Fetch {
        screen,
        key: model.drill_key(screen),
        after: None,
    }
}

fn settle<T>(pane: &mut Pane<T>, load: Load<T>) -> (bool, bool) {
    let working = load.is_working();
    let fresh = is_fresh(&pane.load, &load);
    pane.load = load;
    pane.asked = false;
    (working, fresh)
}

fn take(model: &mut Model, answer: Answer, effects: &mut Vec<Effect>) {
    let (screen, (working, fresh)) = match answer {
        Answer::Overview(load) => (Screen::Overview, settle(&mut model.overview, load)),
        Answer::Brief(load) => (Screen::Brief, settle(&mut model.brief, load)),
        Answer::Changes(load) => (Screen::Changes, settle(&mut model.changes, load)),
        Answer::Record(load) => (Screen::Record, settle(&mut model.record, load)),
        Answer::Data(load) => (Screen::Data, settle(&mut model.data, load)),
        Answer::Campaign { key, load } if model.is_open(&key) => {
            (Screen::Campaign, settle(&mut model.campaign, load))
        }
        Answer::Segments { key, load } if model.is_open(&key) => {
            (Screen::Segments, settle(&mut model.segments, load))
        }
        Answer::Campaign { .. } | Answer::Segments { .. } => return,
    };
    if fresh {
        model.start_grow(screen);
    }
    clamp(model, screen);
    if working {
        effects.push(Effect::Fetch {
            screen,
            key: model.drill_key(screen),
            after: Some(RECHECK),
        });
    }
}

fn is_fresh<T>(old: &Load<T>, new: &Load<T>) -> bool {
    new.answer().is_some() && !(old.stale_job().is_some() && new.stale_job().is_some())
}

fn clamp(model: &mut Model, screen: Screen) {
    let last = model.rows(screen).saturating_sub(1);
    on_pane_mut!(model, screen, pane => pane.cursor = pane.cursor.min(last));
}

fn go(model: &mut Model, screen: Screen, effects: &mut Vec<Effect>) {
    if screen.is_drill() {
        match model.drill.as_mut() {
            Some(drill) => drill.view = screen,
            None => return,
        }
    }
    switch(model, screen, effects);
}

fn switch(model: &mut Model, screen: Screen, effects: &mut Vec<Effect>) {
    if screen != model.screen {
        model.start_sweep();
    }
    model.screen = screen;
    model.focus = screen.list();
    if model.is_running() && model.is_loading(screen) && model.ask(screen) {
        effects.push(fetch(model, screen));
    }
}

fn open(model: &mut Model, effects: &mut Vec<Effect>) {
    let cursor = model.cursor(model.screen);
    let target = match model.screen {
        Screen::Overview => model
            .overview
            .load
            .answer()
            .and_then(|home| home.data.campaigns.get(cursor))
            .map(|row| (row.subject.key.clone(), row.subject.name.clone())),
        Screen::Changes => model
            .changes
            .load
            .answer()
            .and_then(|changes| changes.data.campaigns.get(cursor))
            .map(|item| {
                let change = shapes::change(item);
                (change.subject.key.clone(), change.subject.name.clone())
            }),
        _ => None,
    };
    let Some((key, name)) = target else {
        return;
    };
    model.open_campaign(key, name);
    switch(model, Screen::Campaign, effects);
}

fn close_drill(model: &mut Model) {
    if let Some(drill) = model.drill.take() {
        model.start_sweep();
        model.screen = drill.back;
        model.focus = drill.back.list();
    }
}

fn step_horizon(model: &mut Model, forward: bool) {
    let count = model
        .campaign
        .load
        .answer()
        .map_or(0, |campaign| shapes::horizons(&campaign.data).len());
    if count == 0 || model.screen != Screen::Campaign {
        return;
    }
    let now = model.horizon();
    set_horizon(
        model,
        if forward {
            (now + 1) % count
        } else {
            (now + count - 1) % count
        },
    );
}

fn set_horizon(model: &mut Model, horizon: usize) {
    if let Some(drill) = model.drill.as_mut() {
        drill.horizon = horizon;
        model.campaign.cursor = 0;
        model.start_grow(Screen::Campaign);
    }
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
        Action::Back => {
            if model.screen.is_drill() {
                close_drill(model);
            }
        }
        Action::Help => model.overlay = Some(Overlay::Help),
        Action::Go(screen) => go(model, screen, effects),
        Action::Open => open(model, effects),
        Action::PrevHorizon => step_horizon(model, false),
        Action::NextHorizon => step_horizon(model, true),
        Action::Refresh => match model.service {
            ServiceState::Failed(_) => {
                model.service = ServiceState::Starting(Step::Looking);
                effects.push(Effect::StartService);
            }
            ServiceState::Running { .. } if !model.is_awaiting(model.screen) => {
                effects.push(fetch(model, model.screen))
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
    let screen = model.screen;
    on_pane_mut!(model, screen, pane => pane.cursor = to(pane.cursor, last));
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
                Some(Hit::Tab(screen) | Hit::Section(screen)) => {
                    act(model, Action::Go(screen), effects)
                }
                Some(Hit::Chip(action)) => act(model, action, effects),
                Some(Hit::Horizon(horizon)) => set_horizon(model, horizon),
                Some(Hit::Tile(tile)) => model.note = Some(tile),
                Some(Hit::Row(index)) => {
                    let again = model.focus == model.screen.list()
                        && index.min(model.rows(model.screen).saturating_sub(1))
                            == model.cursor(model.screen);
                    model.focus = model.screen.list();
                    move_cursor(model, |_, last| index.min(last));
                    if again {
                        act(model, Action::Open, effects);
                    }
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
