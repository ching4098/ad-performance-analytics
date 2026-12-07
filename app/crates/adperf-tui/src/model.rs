use std::time::Duration;

use adperf_client::contract::{EnvelopeBriefPayload, EnvelopeHomePayload, Job, Reason, Say};
use adperf_client::startup::{Failure, Step};
use crossterm::event::{KeyEvent, MouseEvent};

use crate::keymap::Action;
use crate::motion::{self, Motion};
use crate::text::spinner;
use crate::theme::Theme;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Screen {
    Overview,
    Brief,
}

impl Screen {
    pub const ALL: [Screen; 2] = [Screen::Overview, Screen::Brief];

    pub fn title(self) -> &'static str {
        match self {
            Screen::Overview => "overview",
            Screen::Brief => "brief",
        }
    }

    pub fn question(self) -> &'static str {
        match self {
            Screen::Overview => "where will my campaigns end up, and what needs me?",
            Screen::Brief => "what should I change, and how did the last advice go?",
        }
    }

    pub fn index(self) -> usize {
        match self {
            Screen::Overview => 0,
            Screen::Brief => 1,
        }
    }

    pub fn list(self) -> Panel {
        match self {
            Screen::Overview => Panel::Campaigns,
            Screen::Brief => Panel::Today,
        }
    }

    pub fn digit(self) -> char {
        match self {
            Screen::Overview => '1',
            Screen::Brief => '2',
        }
    }
}

#[derive(Clone, Debug)]
pub enum Load<T> {
    Loading,
    Ready(T),
    Stale { answer: T, job: Job },
    Computing(Job),
    Failed { job: Job, say: Say },
    Empty(Reason),
    Refused(Say),
    Broken(String),
}

impl<T> Load<T> {
    pub fn answer(&self) -> Option<&T> {
        match self {
            Load::Ready(answer) | Load::Stale { answer, .. } => Some(answer),
            _ => None,
        }
    }

    pub fn is_loading(&self) -> bool {
        matches!(self, Load::Loading)
    }

    pub fn is_working(&self) -> bool {
        matches!(self, Load::Computing(_) | Load::Stale { .. })
    }

    pub fn stale_job(&self) -> Option<&Job> {
        match self {
            Load::Stale { job, .. } => Some(job),
            _ => None,
        }
    }

    pub fn job(&self) -> Option<&Job> {
        match self {
            Load::Computing(job) | Load::Stale { job, .. } | Load::Failed { job, .. } => Some(job),
            _ => None,
        }
    }
}

#[derive(Clone, Debug)]
pub struct Pane<T> {
    pub load: Load<T>,
    pub cursor: usize,
    pub asked: bool,
}

impl<T> Pane<T> {
    pub fn new() -> Self {
        Pane {
            load: Load::Loading,
            cursor: 0,
            asked: false,
        }
    }
}

impl<T> Default for Pane<T> {
    fn default() -> Self {
        Pane::new()
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum ServiceState {
    Starting(Step),
    Running { port: u16 },
    Failed(Failure),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Panel {
    Campaigns,
    Selected,
    NeedsYou,
    Missing,
    Today,
    Detail,
    FollowUps,
    Notes,
}

impl Panel {
    pub fn is_list(self) -> bool {
        matches!(self, Panel::Campaigns | Panel::Today)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Tile {
    Campaigns,
    Leading,
    NeedsYou,
    Missing,
}

impl Tile {
    pub const ALL: [Tile; 4] = [
        Tile::Campaigns,
        Tile::Leading,
        Tile::NeedsYou,
        Tile::Missing,
    ];

    pub fn explanation(self) -> &'static str {
        match self {
            Tile::Campaigns => {
                "campaigns: the campaigns the engine read, out of all in your data. Each has a forecast of where it will end up."
            }
            Tile::Leading => {
                "leading: the campaign with the highest best estimate of conversions. It is a forecast, not a result."
            }
            Tile::NeedsYou => {
                "needs you: recommendations waiting for your decision. Press b to open the brief."
            }
            Tile::Missing => {
                "missing data: analyses the engine could not run yet, and what each one needs."
            }
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Hit {
    Tab(Screen),
    Chip(Action),
    Tile(Tile),
    Panel(Panel),
    Head,
    Row(usize),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Overlay {
    Help,
}

#[derive(Clone, Debug)]
pub struct Model {
    pub screen: Screen,
    pub service: ServiceState,
    pub overview: Pane<EnvelopeHomePayload>,
    pub brief: Pane<EnvelopeBriefPayload>,
    pub overlay: Option<Overlay>,
    pub tick: u32,
    pub ascii: bool,
    pub theme: Theme,
    pub size: (u16, u16),
    pub hover: Option<Hit>,
    pub focus: Panel,
    pub note: Option<Tile>,
    pub motion: Motion,
    pub quit: bool,
}

impl Model {
    pub fn new(ascii: bool) -> Self {
        Model {
            screen: Screen::Overview,
            service: ServiceState::Starting(Step::Looking),
            overview: Pane::new(),
            brief: Pane::new(),
            overlay: None,
            tick: 0,
            ascii,
            theme: Theme::default(),
            size: (0, 0),
            hover: None,
            focus: Panel::Campaigns,
            note: None,
            motion: Motion::new(true),
            quit: false,
        }
    }

    pub fn grow(&self, screen: Screen) -> f64 {
        match (self.motion.on, self.motion.grow[screen.index()]) {
            (true, Some(start)) => {
                motion::ease_out(motion::progress(self.tick, start, motion::GROW_TICKS))
            }
            _ => 1.0,
        }
    }

    pub fn sweep(&self) -> Option<f64> {
        let start = self.motion.sweep.filter(|_| self.motion.on)?;
        Some(motion::progress(self.tick, start, motion::SWEEP_TICKS).clamp(0.0, 1.0))
    }

    pub fn pulse(&self) -> f64 {
        if self.motion.on {
            motion::pulse_level(self.tick)
        } else {
            0.0
        }
    }

    pub fn spin(&self) -> char {
        match (self.motion.on, self.ascii) {
            (true, _) => spinner(self.tick, self.ascii),
            (false, false) => '…',
            (false, true) => '.',
        }
    }

    pub fn cadence(&self) -> Option<Duration> {
        if !self.motion.on {
            return None;
        }
        let working = matches!(self.service, ServiceState::Starting(_))
            || (self.is_running() && self.is_awaiting(self.screen));
        let settling = self.motion.grow.iter().any(Option::is_some) || self.motion.sweep.is_some();
        if working || settling {
            Some(motion::TICK)
        } else if self.is_running() {
            Some(motion::PULSE_STEP)
        } else {
            None
        }
    }

    pub fn step(&mut self) {
        self.tick = self.tick.wrapping_add(1);
        let done =
            |start: Option<u32>, span: u32| start.filter(|&at| self.tick.wrapping_sub(at) < span);
        let grow = self
            .motion
            .grow
            .map(|start| done(start, motion::GROW_TICKS));
        let sweep = done(self.motion.sweep, motion::SWEEP_TICKS);
        self.motion.grow = grow;
        self.motion.sweep = sweep;
    }

    pub fn start_grow(&mut self, screen: Screen) {
        if self.motion.on {
            self.motion.grow[screen.index()] = Some(self.tick);
        }
    }

    pub fn start_sweep(&mut self) {
        if self.motion.on {
            self.motion.sweep = Some(self.tick);
        }
    }

    pub fn stale_job(&self) -> Option<String> {
        let job = match self.screen {
            Screen::Overview => self.overview.load.stale_job(),
            Screen::Brief => self.brief.load.stale_job(),
        };
        job.filter(|_| self.is_running())
            .map(|job| job.say.text.clone())
    }

    pub fn is_running(&self) -> bool {
        matches!(self.service, ServiceState::Running { .. })
    }

    pub fn waiting(&self) -> Option<i64> {
        self.overview.load.answer().map(|home| home.data.waiting)
    }

    pub fn rows(&self, screen: Screen) -> usize {
        match screen {
            Screen::Overview => self
                .overview
                .load
                .answer()
                .map_or(0, |home| home.data.campaigns.len()),
            Screen::Brief => self
                .brief
                .load
                .answer()
                .map_or(0, |brief| brief.data.items.len()),
        }
    }

    pub fn cursor(&self, screen: Screen) -> usize {
        match screen {
            Screen::Overview => self.overview.cursor,
            Screen::Brief => self.brief.cursor,
        }
    }

    pub fn is_loading(&self, screen: Screen) -> bool {
        match screen {
            Screen::Overview => self.overview.load.is_loading(),
            Screen::Brief => self.brief.load.is_loading(),
        }
    }

    pub fn ask(&mut self, screen: Screen) -> bool {
        let asked = match screen {
            Screen::Overview => &mut self.overview.asked,
            Screen::Brief => &mut self.brief.asked,
        };
        !std::mem::replace(asked, true)
    }

    pub fn is_awaiting(&self, screen: Screen) -> bool {
        match screen {
            Screen::Overview => self.overview.load.is_loading() || self.overview.load.is_working(),
            Screen::Brief => self.brief.load.is_loading() || self.brief.load.is_working(),
        }
    }

    pub fn job(&self) -> Option<&Job> {
        match self.screen {
            Screen::Overview => self.overview.load.job(),
            Screen::Brief => self.brief.load.job(),
        }
    }

    pub fn as_of(&self) -> Option<String> {
        match self.screen {
            Screen::Overview => self
                .overview
                .load
                .answer()
                .map(|home| home.as_of.to_string()),
            Screen::Brief => self
                .brief
                .load
                .answer()
                .map(|brief| brief.as_of.to_string()),
        }
    }
}

#[derive(Clone, Debug)]
pub enum Answer {
    Overview(Load<EnvelopeHomePayload>),
    Brief(Load<EnvelopeBriefPayload>),
}

#[derive(Clone, Debug)]
pub enum Msg {
    Key(KeyEvent),
    Mouse(MouseEvent),
    Resize(u16, u16),
    Service(ServiceState),
    Answer(Answer),
    Tick,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Effect {
    Fetch {
        screen: Screen,
        after: Option<Duration>,
    },
    StartService,
}
