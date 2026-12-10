use adperf_client::route::Verdict;
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};

use crate::keymap::Action;
use crate::model::{Effect, Model};
use crate::screens::text_lines;
use crate::sheet::{Choice, Exit, SheetFrame, buttons, draw_frame, verdict_word};
use crate::widgets::Tone;

pub const EFFECT_WORDS: &str =
    "Records your decision. It changes nothing in an ad account, and it cannot be undone yet.";

#[derive(Clone, Debug)]
pub struct Confirm {
    pub id: String,
    pub verdict: Verdict,
    pub say: String,
    pub focus: Choice,
    pub sending: bool,
    pub problem: Option<String>,
}

impl Confirm {
    pub fn new(id: String, verdict: Verdict, say: String) -> Confirm {
        Confirm {
            id,
            verdict,
            say,
            focus: Choice::Safe,
            sending: false,
            problem: None,
        }
    }

    pub fn act(&mut self, action: Action, effects: &mut Vec<Effect>) -> Exit {
        match action {
            Action::Flip if !self.sending => {
                self.focus = self.focus.flip();
                Exit::Stay
            }
            Action::Accept if self.sending => Exit::Stay,
            Action::Accept if self.focus == Choice::Safe => Exit::Close,
            Action::Accept => {
                self.sending = true;
                self.problem = None;
                effects.push(Effect::Decide {
                    id: self.id.clone(),
                    verdict: self.verdict,
                });
                Exit::Sent
            }
            Action::Cancel if self.sending => Exit::Stay,
            Action::Cancel => Exit::Close,
            _ => Exit::Stay,
        }
    }
}

#[cfg(kani)]
mod proofs;

pub fn draw(model: &Model, confirm: &Confirm, frame: &mut Frame, rect: Rect) {
    let theme = &model.theme;
    let width = rect.width.saturating_sub(6) as usize;
    let verb = verdict_word(confirm.verdict);
    let mut body = vec![Line::from(Span::styled(
        format!("{verb} {}?", confirm.id),
        crate::screens::bold(theme.text),
    ))];
    body.push(Line::from(""));
    body.extend(text_lines(&confirm.say, width, theme.text));
    body.push(Line::from(""));
    body.extend(text_lines(EFFECT_WORDS, width, theme.muted));
    if confirm.sending {
        body.push(Line::from(""));
        body.push(Line::from(Span::styled(
            format!("{} recording it", model.spin()),
            theme.warn,
        )));
    }
    if let Some(problem) = &confirm.problem {
        body.push(Line::from(""));
        body.extend(text_lines(problem, width, theme.bad));
    }
    let foot = vec![
        Line::from(""),
        buttons(model, "Cancel", Some(verb), confirm.focus),
    ];
    draw_frame(
        model,
        frame,
        rect,
        SheetFrame {
            title: &format!("{} advice", verb.to_lowercase()),
            tone: Tone::Normal,
            body,
            foot,
        },
    );
}
