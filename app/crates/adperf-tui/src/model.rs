use std::time::Duration;

use adperf_client::contract::{EnvelopeBriefPayload, EnvelopeHomePayload, Job, Reason, Say};
use adperf_client::startup::{Failure, Step};
use crossterm::event::KeyEvent;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Screen {
    Overview,
    Brief,
}

impl Screen {
    pub const ALL: [Screen; 2] = [Screen::Overview, Screen::Brief];

    pub fn title(self) -> &'static str {
        match self {
            Screen::Overview => "Overview",
            Screen::Brief => "Brief",
        }
    }

    pub fn question(self) -> &'static str {
        match self {
            Screen::Overview => "Where will my campaigns end up, and what needs me?",
            Screen::Brief => "What should I change, and how did the last advice go?",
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
            quit: false,
        }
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
