use adperf_client::contract::{DecisionAnswer, Job, Say};
use adperf_client::route::Verdict;
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};
use ratatui::widgets::{Clear, Paragraph};

use crate::confirm::Confirm;
use crate::keymap::SheetKeys;
use crate::layout::inner;
use crate::model::{Load, Model};
use crate::screens::{fit, padded};
use crate::upload::Upload;
use crate::widgets::{Tone, panel};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[cfg_attr(kani, derive(kani::Arbitrary))]
pub enum Choice {
    Safe,
    Go,
}

impl Choice {
    pub fn flip(self) -> Choice {
        match self {
            Choice::Safe => Choice::Go,
            Choice::Go => Choice::Safe,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Exit {
    Stay,
    Close,
    Overview,
    Sent,
}

#[derive(Clone, Debug)]
pub enum Sheet {
    Decide(Confirm),
    Upload(Upload),
}

impl Sheet {
    pub fn keys(&self) -> SheetKeys {
        match self {
            Sheet::Decide(_) => SheetKeys::Confirm,
            Sheet::Upload(upload) => upload.keys(),
        }
    }

    pub fn height(&self) -> u16 {
        match self {
            Sheet::Decide(_) => 13,
            Sheet::Upload(upload) => upload.height(),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Purpose {
    Commit,
    Decision,
}

#[derive(Clone, Debug)]
pub struct Working {
    pub purpose: Purpose,
    pub load: Load<Job>,
}

#[derive(Clone, Debug)]
pub enum Decided {
    Recorded(DecisionAnswer),
    Queued(Job),
    Refused(Say),
    Broken(String),
}

pub fn verdict_word(verdict: Verdict) -> &'static str {
    match verdict {
        Verdict::Approved => "Approve",
        Verdict::Rejected => "Reject",
        Verdict::Pending => "Undo",
    }
}

pub fn buttons(model: &Model, safe: &str, go: Option<&str>, focus: Choice) -> Line<'static> {
    let theme = &model.theme;
    let one = |label: &str, lit: bool| {
        if lit {
            Span::styled(format!("[ {label} ]"), theme.pill)
        } else {
            Span::styled(format!("  {label}  "), theme.text)
        }
    };
    let mut spans = vec![Span::raw(" "), one(safe, focus == Choice::Safe)];
    if let Some(go) = go {
        spans.push(Span::raw("   "));
        spans.push(one(go, focus == Choice::Go));
    }
    Line::from(spans)
}

pub fn modal(content: Rect, wanted: u16) -> Rect {
    let width = content.width.min(76);
    let height = wanted.min(content.height);
    Rect::new(
        content.x + (content.width - width) / 2,
        content.y + (content.height - height) / 2,
        width,
        height,
    )
}

pub struct SheetFrame<'a> {
    pub title: &'a str,
    pub tone: Tone,
    pub body: Vec<Line<'static>>,
    pub foot: Vec<Line<'static>>,
}

pub fn draw_frame(model: &Model, frame: &mut Frame, rect: Rect, sheet: SheetFrame) {
    frame.render_widget(Clear, rect);
    frame.render_widget(
        panel(model, sheet.title, true, sheet.tone).style(model.theme.raised),
        rect,
    );
    let body = inner(rect);
    let foot = sheet.foot.len() as u16;
    let top = Rect::new(body.x, body.y, body.width, body.height.saturating_sub(foot));
    let lines = fit(sheet.body, top.height as usize, &model.theme, model.ascii);
    frame.render_widget(Paragraph::new(lines), padded(top));
    let bottom = Rect::new(
        body.x,
        body.y + body.height.saturating_sub(foot),
        body.width,
        foot.min(body.height),
    );
    frame.render_widget(Paragraph::new(sheet.foot), padded(bottom));
}

pub fn draw(model: &Model, frame: &mut Frame, rect: Rect) {
    match &model.sheet {
        Some(Sheet::Decide(confirm)) => crate::confirm::draw(model, confirm, frame, rect),
        Some(Sheet::Upload(upload)) => crate::upload::draw(model, upload, frame, rect),
        None => {}
    }
}
