use adperf_client::route::Segment;
use std::time::Duration;

use adperf_client::contract::{
    EnvelopeBriefPayload, EnvelopeCampaignPayload, EnvelopeCapabilitiesPayload,
    EnvelopeChangesPayload, EnvelopeHomePayload, EnvelopeSegmentsPayload,
    EnvelopeTrackRecordPayload, EnvelopeUploadsPayload, Job, Reason, Say,
};
use adperf_client::startup::{Failure, Step};
use crossterm::event::{KeyEvent, MouseEvent};

use crate::keymap::Action;
use crate::motion::{self, Motion};
use crate::shapes;
use crate::sheet::{Decided, Purpose, Sheet, Working};
use crate::text::spinner;
use crate::theme::Theme;
use crate::upload::UploadMsg;
use adperf_client::route::Verdict;
use adperf_client::upload::{HandleId, UploadPlatform};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[cfg_attr(kani, derive(kani::Arbitrary))]
pub enum Screen {
    Overview,
    Brief,
    Changes,
    Record,
    Data,
    Campaign,
    Segments,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Landing {
    Tab(Screen),
    Campaign(Segment),
}

impl Screen {
    pub const COUNT: usize = 7;

    pub const ALL: [Screen; Screen::COUNT] = [
        Screen::Overview,
        Screen::Brief,
        Screen::Changes,
        Screen::Record,
        Screen::Data,
        Screen::Campaign,
        Screen::Segments,
    ];

    pub const TABS: [Screen; 5] = [
        Screen::Overview,
        Screen::Brief,
        Screen::Changes,
        Screen::Record,
        Screen::Data,
    ];

    pub fn title(self) -> &'static str {
        match self {
            Screen::Overview => "overview",
            Screen::Brief => "brief",
            Screen::Changes => "changes",
            Screen::Record => "record",
            Screen::Data => "data",
            Screen::Campaign => "campaign",
            Screen::Segments => "segments",
        }
    }

    pub fn question(self) -> &'static str {
        match self {
            Screen::Overview => "where will my campaigns end up, and what needs me?",
            Screen::Brief => "what should I change, and how did the last advice go?",
            Screen::Changes => "what moved since last week, and is it real?",
            Screen::Record => "can I trust these ranges?",
            Screen::Data => "what have I given it, and what would unlock more?",
            Screen::Campaign => "how is this campaign landing, day by day?",
            Screen::Segments => "which segments do best in this campaign, and is it clear?",
        }
    }

    pub fn index(self) -> usize {
        match self {
            Screen::Overview => 0,
            Screen::Brief => 1,
            Screen::Changes => 2,
            Screen::Record => 3,
            Screen::Data => 4,
            Screen::Campaign => 5,
            Screen::Segments => 6,
        }
    }

    pub fn list(self) -> Panel {
        match self {
            Screen::Overview => Panel::Campaigns,
            Screen::Brief => Panel::Today,
            Screen::Changes => Panel::Moves,
            Screen::Record => Panel::Kinds,
            Screen::Data => Panel::Asks,
            Screen::Campaign => Panel::Days,
            Screen::Segments => Panel::Ranking,
        }
    }

    pub fn digit(self) -> Option<char> {
        match self {
            Screen::Overview => Some('1'),
            Screen::Brief => Some('2'),
            Screen::Changes => Some('3'),
            Screen::Record => Some('4'),
            Screen::Data => Some('5'),
            Screen::Campaign | Screen::Segments => None,
        }
    }

    pub fn is_drill(self) -> bool {
        matches!(self, Screen::Campaign | Screen::Segments)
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
    Summary,
    Moves,
    Days,
    Ranking,
    Kinds,
    Asks,
    Uploads,
}

impl Panel {
    pub fn is_list(self) -> bool {
        matches!(
            self,
            Panel::Campaigns
                | Panel::Today
                | Panel::Moves
                | Panel::Days
                | Panel::Ranking
                | Panel::Kinds
                | Panel::Asks
        )
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Tile {
    Campaigns,
    Leading,
    NeedsYou,
    Missing,
    Now,
    Before,
    Arriving,
    Shifts,
    SoFar,
    Estimate,
    Range,
    Cost,
}

impl Tile {
    pub const OVERVIEW: [Tile; 4] = [
        Tile::Campaigns,
        Tile::Leading,
        Tile::NeedsYou,
        Tile::Missing,
    ];

    pub fn of(screen: Screen) -> Option<[Tile; 4]> {
        match screen {
            Screen::Overview => Some(Tile::OVERVIEW),
            Screen::Changes => Some([Tile::Now, Tile::Before, Tile::Arriving, Tile::Shifts]),
            Screen::Campaign => Some([Tile::SoFar, Tile::Estimate, Tile::Range, Tile::Cost]),
            Screen::Brief | Screen::Segments | Screen::Record | Screen::Data => None,
        }
    }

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
            Tile::Now => {
                "this window: the total for the latest window, as forecast so far. Late conversions can still change it."
            }
            Tile::Before => {
                "before: the same total for the window just before it, the one this window is compared with."
            }
            Tile::Arriving => {
                "still to arrive: the part of this window's total the engine expects after today."
            }
            Tile::Shifts => {
                "real shifts: campaigns whose change is larger than normal day-to-day variation, out of all compared."
            }
            Tile::SoFar => "so far: what has been counted up to the as-of day.",
            Tile::Estimate => {
                "best estimate: where the campaign will end up once late conversions arrive. A forecast, not a result."
            }
            Tile::Range => {
                "80% range: the engine expects the final number inside this range four times out of five."
            }
            Tile::Cost => {
                "cost per conversion: the forecast cost for each conversion, against the cost so far."
            }
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Hit {
    Tab(Screen),
    Section(Screen),
    Horizon(usize),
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

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Drill {
    pub key: String,
    pub name: String,
    pub back: Screen,
    pub view: Screen,
    pub horizon: usize,
}

macro_rules! on_pane {
    ($model:expr, $screen:expr, $pane:ident => $body:expr) => {
        match $screen {
            Screen::Overview => {
                let $pane = &$model.overview;
                $body
            }
            Screen::Brief => {
                let $pane = &$model.brief;
                $body
            }
            Screen::Changes => {
                let $pane = &$model.changes;
                $body
            }
            Screen::Record => {
                let $pane = &$model.record;
                $body
            }
            Screen::Data => {
                let $pane = &$model.data;
                $body
            }
            Screen::Campaign => {
                let $pane = &$model.campaign;
                $body
            }
            Screen::Segments => {
                let $pane = &$model.segments;
                $body
            }
        }
    };
}

macro_rules! on_pane_mut {
    ($model:expr, $screen:expr, $pane:ident => $body:expr) => {
        match $screen {
            Screen::Overview => {
                let $pane = &mut $model.overview;
                $body
            }
            Screen::Brief => {
                let $pane = &mut $model.brief;
                $body
            }
            Screen::Changes => {
                let $pane = &mut $model.changes;
                $body
            }
            Screen::Record => {
                let $pane = &mut $model.record;
                $body
            }
            Screen::Data => {
                let $pane = &mut $model.data;
                $body
            }
            Screen::Campaign => {
                let $pane = &mut $model.campaign;
                $body
            }
            Screen::Segments => {
                let $pane = &mut $model.segments;
                $body
            }
        }
    };
}

pub(crate) use on_pane_mut;

#[derive(Clone, Debug)]
pub struct Model {
    pub screen: Screen,
    pub service: ServiceState,
    pub overview: Pane<EnvelopeHomePayload>,
    pub brief: Pane<EnvelopeBriefPayload>,
    pub changes: Pane<EnvelopeChangesPayload>,
    pub record: Pane<EnvelopeTrackRecordPayload>,
    pub data: Pane<EnvelopeCapabilitiesPayload>,
    pub uploads: Load<EnvelopeUploadsPayload>,
    pub campaign: Pane<EnvelopeCampaignPayload>,
    pub segments: Pane<EnvelopeSegmentsPayload>,
    pub drill: Option<Drill>,
    pub overlay: Option<Overlay>,
    pub tick: u32,
    pub ascii: bool,
    pub theme: Theme,
    pub size: (u16, u16),
    pub hover: Option<Hit>,
    pub focus: Panel,
    pub note: Option<Tile>,
    pub motion: Motion,
    pub sheet: Option<Sheet>,
    pub working: Option<Working>,
    pub notice: Option<String>,
    pub quit: bool,
}

impl Model {
    pub fn new(ascii: bool) -> Self {
        Model {
            screen: Screen::Overview,
            service: ServiceState::Starting(Step::Looking),
            overview: Pane::new(),
            brief: Pane::new(),
            changes: Pane::new(),
            record: Pane::new(),
            data: Pane::new(),
            uploads: Load::Loading,
            campaign: Pane::new(),
            segments: Pane::new(),
            drill: None,
            overlay: None,
            tick: 0,
            ascii,
            theme: Theme::default(),
            size: (0, 0),
            hover: None,
            focus: Panel::Campaigns,
            note: None,
            motion: Motion::new(true),
            sheet: None,
            working: None,
            notice: None,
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
            || (self.is_running() && (self.is_awaiting(self.screen) || self.is_busy()));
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
        let job = on_pane!(self, self.screen, pane => pane.load.stale_job());
        job.filter(|_| self.is_running())
            .map(|job| job.say.text.clone())
    }

    pub fn is_busy(&self) -> bool {
        self.working
            .as_ref()
            .is_some_and(|w| matches!(w.load, Load::Loading | Load::Computing(_)))
            || matches!(&self.sheet, Some(Sheet::Upload(u)) if !u.is_entering())
    }

    pub fn is_running(&self) -> bool {
        matches!(self.service, ServiceState::Running { .. })
    }

    pub fn waiting(&self) -> Option<i64> {
        self.overview.load.answer().map(|home| home.data.waiting)
    }

    pub fn horizon(&self) -> usize {
        self.drill.as_ref().map_or(0, |drill| drill.horizon)
    }

    pub fn drill_key(&self, screen: Screen) -> Option<String> {
        self.drill
            .as_ref()
            .filter(|_| screen.is_drill())
            .map(|drill| drill.key.clone())
    }

    pub fn is_open(&self, key: &str) -> bool {
        self.drill.as_ref().is_some_and(|drill| drill.key == key)
    }

    pub fn land(&mut self, landing: Landing) {
        self.screen = match landing {
            Landing::Tab(screen) => screen,
            Landing::Campaign(segment) => {
                let key = segment.as_str().to_owned();
                self.open_campaign(key.clone(), key);
                Screen::Campaign
            }
        };
        self.focus = self.screen.list();
    }

    pub fn open_campaign(&mut self, key: String, name: String) {
        let same = self.is_open(&key);
        if !same {
            self.campaign = Pane::new();
            self.segments = Pane::new();
        }
        self.drill = Some(Drill {
            back: self.screen,
            view: Screen::Campaign,
            horizon: if same { self.horizon() } else { 0 },
            key,
            name,
        });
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
            Screen::Changes => self
                .changes
                .load
                .answer()
                .map_or(0, |changes| changes.data.campaigns.len()),
            Screen::Record => self
                .record
                .load
                .answer()
                .map_or(0, |record| crate::record::rows(&record.data).len()),
            Screen::Data => self
                .data
                .load
                .answer()
                .map_or(0, |data| data.data.capabilities.len()),
            Screen::Campaign => self.campaign.load.answer().map_or(0, |campaign| {
                shapes::days(&campaign.data, self.horizon()).len()
            }),
            Screen::Segments => self
                .segments
                .load
                .answer()
                .map_or(0, |segments| shapes::ranking(&segments.data).len()),
        }
    }

    pub fn cursor(&self, screen: Screen) -> usize {
        on_pane!(self, screen, pane => pane.cursor)
    }

    pub fn is_loading(&self, screen: Screen) -> bool {
        on_pane!(self, screen, pane => pane.load.is_loading())
    }

    pub fn ask(&mut self, screen: Screen) -> bool {
        let asked = on_pane_mut!(self, screen, pane => &mut pane.asked);
        !std::mem::replace(asked, true)
    }

    pub fn is_awaiting(&self, screen: Screen) -> bool {
        on_pane!(self, screen, pane => pane.load.is_loading() || pane.load.is_working())
    }

    pub fn job(&self) -> Option<&Job> {
        on_pane!(self, self.screen, pane => pane.load.job())
    }

    pub fn as_of(&self) -> Option<String> {
        on_pane!(self, self.screen, pane => pane.load.answer().map(|found| found.as_of.to_string()))
    }
}

#[derive(Clone, Debug)]
pub enum Answer {
    Overview(Load<EnvelopeHomePayload>),
    Brief(Load<EnvelopeBriefPayload>),
    Changes(Load<EnvelopeChangesPayload>),
    Record(Load<EnvelopeTrackRecordPayload>),
    Data(Load<EnvelopeCapabilitiesPayload>),
    Uploads(Load<EnvelopeUploadsPayload>),
    Campaign {
        key: String,
        load: Load<EnvelopeCampaignPayload>,
    },
    Segments {
        key: String,
        load: Load<EnvelopeSegmentsPayload>,
    },
}

#[derive(Clone, Debug)]
pub enum Msg {
    Key(KeyEvent),
    Mouse(MouseEvent),
    Resize(u16, u16),
    Service(ServiceState),
    Answer(Box<Answer>),
    Upload(Box<UploadMsg>),
    Decided(Box<Decided>),
    Job {
        purpose: Purpose,
        load: Box<Load<Job>>,
    },
    Tick,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Effect {
    Fetch {
        screen: Screen,
        key: Option<String>,
        after: Option<Duration>,
    },
    StartService,
    Choose {
        path: String,
    },
    Preview {
        handle: HandleId,
        platform: UploadPlatform,
    },
    Commit {
        handle: HandleId,
    },
    Release {
        handle: HandleId,
    },
    Decide {
        id: String,
        verdict: Verdict,
    },
    PollJob {
        id: String,
        purpose: Purpose,
        after: Duration,
    },
}
