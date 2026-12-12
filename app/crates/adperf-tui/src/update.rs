use std::time::Duration;

use crate::confirm::Confirm;
use crate::keymap::{self, Action};
use crate::model::{
    Answer, Effect, Hit, Load, Model, Msg, Overlay, Pane, Screen, ServiceState, on_pane_mut,
};
use crate::shapes;
use crate::sheet::{Decided, Exit, Purpose, Sheet, Working};
use crate::upload::{Upload, UploadMsg};
use crate::view;
use adperf_client::contract::{
    DecisionAnswerOutcome, DecisionAnswerVerdict, JobState, PickVerdict,
};
use adperf_client::route::Verdict;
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
        Msg::Upload(msg) => upload_msg(&mut model, *msg, &mut effects),
        Msg::Decided(decided) => decided_msg(&mut model, *decided, &mut effects),
        Msg::Job { purpose, load } => job_msg(&mut model, purpose, *load, &mut effects),
        Msg::Resize(width, height) => model.size = (width, height),
        Msg::Mouse(event) => mouse(&mut model, event, &mut effects),
        Msg::Key(event) => {
            model.hover = None;
            model.note = None;
            model.notice = None;
            if model.sheet.is_some() {
                sheet_key(&mut model, &event, &mut effects);
            } else if let Some(action) = keymap::resolve(&event, model.screen) {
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
        Answer::Uploads(load) => {
            model.uploads = load;
            return;
        }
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
    if model.sheet.is_some() {
        sheet_act(model, action, effects);
        return;
    }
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
        Action::Approve => decide(model, Verdict::Approved),
        Action::Reject => decide(model, Verdict::Rejected),
        Action::Upload => open_upload(model),
        Action::Flip | Action::Accept | Action::Cancel | Action::Platform | Action::Mapping => {}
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
        MouseEventKind::ScrollUp | MouseEventKind::ScrollDown if model.sheet.is_some() => {}
        MouseEventKind::ScrollUp if model.focus.is_list() => act(model, Action::Up, effects),
        MouseEventKind::ScrollDown if model.focus.is_list() => act(model, Action::Down, effects),
        _ => {}
    }
}

fn open_upload(model: &mut Model) {
    if !model.is_running() {
        model.notice = Some("The service is not running yet.".to_owned());
        return;
    }
    model.sheet = Some(Sheet::Upload(Upload::new()));
}

fn decide(model: &mut Model, verdict: Verdict) {
    if model.screen != Screen::Brief {
        return;
    }
    if model.working.is_some() {
        model.notice = Some("Wait for the update to finish before deciding.".to_owned());
        return;
    }
    let Load::Ready(envelope) = &model.brief.load else {
        model.notice = Some("Wait for the update to finish before deciding.".to_owned());
        return;
    };
    let cursor = model
        .brief
        .cursor
        .min(envelope.data.items.len().saturating_sub(1));
    let Some(pick) = envelope.data.items.get(cursor) else {
        return;
    };
    match pick.verdict {
        PickVerdict::Pending => {
            model.sheet = Some(Sheet::Decide(Confirm::new(
                pick.recommendation_id.clone(),
                verdict,
                pick.say.text.clone(),
            )));
        }
        PickVerdict::Approved => model.notice = Some("This advice is already approved.".to_owned()),
        PickVerdict::Rejected => model.notice = Some("This advice is already rejected.".to_owned()),
    }
}

fn sheet_key(model: &mut Model, event: &crossterm::event::KeyEvent, effects: &mut Vec<Effect>) {
    let Some(sheet) = model.sheet.as_ref() else {
        return;
    };
    let entering = matches!(sheet, Sheet::Upload(upload) if upload.is_entering());
    match keymap::resolve_sheet(event, sheet.keys()) {
        Some(action) => sheet_act(model, action, effects),
        None if entering => {
            if let Some(Sheet::Upload(upload)) = model.sheet.as_mut() {
                upload.type_key(event);
            }
        }
        None => {}
    }
}

fn sheet_act(model: &mut Model, action: Action, effects: &mut Vec<Effect>) {
    if action == Action::ForceQuit {
        model.quit = true;
        return;
    }
    let working = model.working.clone();
    let exit = match model.sheet.as_mut() {
        Some(Sheet::Decide(confirm)) => confirm.act(action, effects),
        Some(Sheet::Upload(upload)) => upload.act(action, working.as_ref(), effects),
        None => return,
    };
    match exit {
        Exit::Stay => {}
        Exit::Close => {
            model.sheet = None;
            settle_working(model);
        }
        Exit::Overview => {
            model.sheet = None;
            model.working = None;
            go(model, Screen::Overview, effects);
        }
        Exit::Sent => {
            if matches!(model.sheet, Some(Sheet::Upload(_))) {
                model.working = Some(Working {
                    purpose: Purpose::Commit,
                    load: Load::Loading,
                });
            }
        }
    }
}

fn settle_working(model: &mut Model) {
    let finished = model
        .working
        .as_ref()
        .is_some_and(|w| !matches!(w.load, Load::Loading | Load::Computing(_)));
    if finished {
        model.working = None;
    }
}

fn upload_msg(model: &mut Model, msg: UploadMsg, effects: &mut Vec<Effect>) {
    if let Some(Sheet::Upload(upload)) = model.sheet.as_mut() {
        upload.on(msg, effects);
    } else if let UploadMsg::Chosen {
        result: Ok(chosen), ..
    } = msg
    {
        effects.push(Effect::Release {
            handle: chosen.handle,
        });
    }
}

fn reread(model: &mut Model, effects: &mut Vec<Effect>) {
    if !model.is_running() {
        return;
    }
    for screen in Screen::TABS {
        if screen == Screen::Overview || screen == model.screen {
            model.ask(screen);
            effects.push(fetch(model, screen));
        } else {
            on_pane_mut!(model, screen, pane => *pane = Pane::new());
        }
    }
    if model.screen.is_drill() {
        let screen = model.screen;
        model.ask(screen);
        effects.push(fetch(model, screen));
    }
}

fn decided_msg(model: &mut Model, decided: Decided, effects: &mut Vec<Effect>) {
    let open = matches!(model.sheet, Some(Sheet::Decide(_)));
    match decided {
        Decided::Recorded(rec) => {
            if open {
                model.sheet = None;
            }
            model.notice = Some(match rec.outcome {
                DecisionAnswerOutcome::AlreadyRecorded => {
                    format!("Already {}: nothing changed.", rec.verdict)
                }
                DecisionAnswerOutcome::Recorded => {
                    let word = match rec.verdict {
                        DecisionAnswerVerdict::Approved => "Approved",
                        DecisionAnswerVerdict::Rejected => "Rejected",
                        DecisionAnswerVerdict::Pending => "Recorded",
                    };
                    format!("{word}: {}", rec.say.text)
                }
            });
            reread(model, effects);
        }
        Decided::Queued(job) => {
            if open {
                model.sheet = None;
            }
            if job.state == JobState::Done {
                model.notice = Some(job.say.text.clone());
                reread(model, effects);
            } else {
                effects.push(Effect::PollJob {
                    id: job.id.clone(),
                    purpose: Purpose::Decision,
                    after: RECHECK,
                });
                model.working = Some(Working {
                    purpose: Purpose::Decision,
                    load: Load::Computing(job),
                });
            }
        }
        Decided::Refused(say) => problem(model, say.text),
        Decided::Broken(text) => problem(model, text),
    }
}

fn problem(model: &mut Model, text: String) {
    if let Some(Sheet::Decide(confirm)) = model.sheet.as_mut() {
        confirm.sending = false;
        confirm.problem = Some(text);
    } else {
        model.notice = Some(text);
    }
}

fn job_msg(
    model: &mut Model,
    purpose: Purpose,
    load: Load<adperf_client::contract::Job>,
    effects: &mut Vec<Effect>,
) {
    if model.working.as_ref().map(|w| w.purpose) != Some(purpose) {
        return;
    }
    let sheet_open = matches!(model.sheet, Some(Sheet::Upload(_)));
    match &load {
        Load::Computing(job) => effects.push(Effect::PollJob {
            id: job.id.clone(),
            purpose,
            after: RECHECK,
        }),
        Load::Ready(job) => {
            model.notice = Some(job.say.text.clone());
            reread(model, effects);
        }
        Load::Failed { say, .. } | Load::Refused(say) => model.notice = Some(say.text.clone()),
        Load::Broken(text) => model.notice = Some(text.clone()),
        Load::Loading | Load::Stale { .. } | Load::Empty(_) => {}
    }
    let ongoing = matches!(load, Load::Computing(_));
    if let Some(working) = model.working.as_mut() {
        working.load = load;
    }
    if !ongoing && !(sheet_open && purpose == Purpose::Commit) {
        model.working = None;
    }
}
