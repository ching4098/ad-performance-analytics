use adperf_client::contract::{EnvelopeUploadPreview, IssueSeverity, UploadPreview};
use adperf_client::upload::{Chosen, Generation, HandleId, Rejection, UploadPlatform};
use crossterm::event::{KeyCode, KeyEvent, KeyModifiers};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};

use crate::keymap::{Action, SheetKeys};
use crate::model::{Effect, Load, Model};
use crate::screens::{bold, kv, plain, text_lines};
use crate::sheet::{Choice, Exit, Purpose, SheetFrame, Working, buttons, draw_frame};
use crate::text::{ellipsis, left, wrap};
use crate::widgets::Tone;

pub const MAPPING_NOTE: &str =
    "Editing a mapping is a script command only. The service has no route for it.";
pub const LOST_NOTE: &str = "That file is no longer held. Choose it again.";

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Input {
    pub text: String,
}

impl Input {
    pub fn press(&mut self, event: &KeyEvent) {
        let ctrl = event.modifiers.contains(KeyModifiers::CONTROL);
        match event.code {
            KeyCode::Char(c) if !ctrl => self.text.push(c),
            KeyCode::Backspace => {
                self.text.pop();
            }
            _ => {}
        }
    }

    pub fn path(&self) -> String {
        let trimmed = self.text.trim();
        let quoted = |q: char| trimmed.len() >= 2 && trimmed.starts_with(q) && trimmed.ends_with(q);
        if quoted('"') || quoted('\'') {
            trimmed[1..trimmed.len() - 1].trim().to_owned()
        } else {
            trimmed.to_owned()
        }
    }
}

#[derive(Clone, Debug)]
pub enum UploadMsg {
    Chosen {
        path: String,
        result: Result<Chosen, Rejection>,
    },
    Issued {
        handle: HandleId,
        generation: Generation,
    },
    Previewed {
        handle: HandleId,
        generation: Generation,
        load: Box<Load<EnvelopeUploadPreview>>,
    },
    Lost(HandleId),
}

#[derive(Clone, Debug)]
pub enum Stage {
    Path {
        input: Input,
        checking: Option<String>,
        refusal: Option<Rejection>,
    },
    Reading {
        chosen: Chosen,
        issued: Option<Generation>,
    },
    Review {
        chosen: Chosen,
        preview: Box<UploadPreview>,
        focus: Choice,
        note: Option<&'static str>,
    },
    Stuck {
        chosen: Chosen,
        text: String,
    },
    Sending,
}

#[derive(Clone, Debug)]
pub struct Upload {
    pub stage: Stage,
}

impl Default for Upload {
    fn default() -> Self {
        Upload::new()
    }
}

pub fn refusal_words(reason: Rejection) -> &'static str {
    match reason {
        Rejection::Missing => "That file does not exist.",
        Rejection::NotAFile => "That is not a file.",
        Rejection::Symlink => "That is a link, not a file.",
        Rejection::ParentSegment => "A path with .. in it is not accepted.",
        Rejection::WrongExtension => "Only .csv exports are read.",
        Rejection::TooLarge => "That file is over 256 MB.",
        Rejection::Unreadable => "That file cannot be read.",
        Rejection::Several => "Drop one file at a time.",
    }
}

fn platform_key(key: &str) -> Option<UploadPlatform> {
    serde_json::from_value(serde_json::Value::String(key.to_owned())).ok()
}

pub fn next_platform(preview: &UploadPreview) -> Option<UploadPlatform> {
    let choices = &preview.platform_choices;
    let at = choices.iter().position(|c| c.key == preview.platform)?;
    (1..=choices.len())
        .map(|step| &choices[(at + step) % choices.len()])
        .find_map(|choice| platform_key(&choice.key))
}

impl Upload {
    pub fn new() -> Upload {
        Upload {
            stage: Stage::Path {
                input: Input::default(),
                checking: None,
                refusal: None,
            },
        }
    }

    pub fn keys(&self) -> SheetKeys {
        match &self.stage {
            Stage::Path { .. } => SheetKeys::Path,
            Stage::Reading { .. } | Stage::Stuck { .. } => SheetKeys::Review,
            Stage::Review { .. } => SheetKeys::Review,
            Stage::Sending => SheetKeys::Working,
        }
    }

    pub fn is_entering(&self) -> bool {
        matches!(self.stage, Stage::Path { .. })
    }

    pub fn height(&self) -> u16 {
        match &self.stage {
            Stage::Path { .. } => 9,
            Stage::Reading { .. } | Stage::Stuck { .. } | Stage::Sending => 9,
            Stage::Review { .. } => 20,
        }
    }

    pub fn handle(&self) -> Option<&HandleId> {
        match &self.stage {
            Stage::Reading { chosen, .. }
            | Stage::Review { chosen, .. }
            | Stage::Stuck { chosen, .. } => Some(&chosen.handle),
            Stage::Path { .. } | Stage::Sending => None,
        }
    }

    pub fn type_key(&mut self, event: &KeyEvent) {
        if let Stage::Path { input, refusal, .. } = &mut self.stage {
            input.press(event);
            *refusal = None;
        }
    }

    fn release(&self, effects: &mut Vec<Effect>) {
        if let Some(handle) = self.handle() {
            effects.push(Effect::Release {
                handle: handle.clone(),
            });
        }
    }

    pub fn act(
        &mut self,
        action: Action,
        working: Option<&Working>,
        effects: &mut Vec<Effect>,
    ) -> Exit {
        match (&mut self.stage, action) {
            (Stage::Path { .. }, Action::Cancel) => Exit::Close,
            (
                Stage::Path {
                    input,
                    checking,
                    refusal,
                },
                Action::Accept,
            ) => {
                let path = input.path();
                if !path.is_empty() {
                    *checking = Some(path.clone());
                    *refusal = None;
                    effects.push(Effect::Choose { path });
                }
                Exit::Stay
            }
            (Stage::Sending, Action::Accept) => match working {
                Some(Working {
                    purpose: Purpose::Commit,
                    load: Load::Ready(_),
                }) => Exit::Overview,
                _ => Exit::Stay,
            },
            (Stage::Sending, Action::Cancel) => Exit::Close,
            (Stage::Review { preview, focus, .. }, Action::Flip) => {
                if !preview.blocked {
                    *focus = focus.flip();
                }
                Exit::Stay
            }
            (Stage::Review { note, .. }, Action::Mapping) => {
                *note = Some(MAPPING_NOTE);
                Exit::Stay
            }
            (
                Stage::Review {
                    chosen, preview, ..
                },
                Action::Platform,
            ) => {
                let chosen = chosen.clone();
                match next_platform(preview) {
                    Some(platform) => {
                        effects.push(Effect::Preview {
                            handle: chosen.handle.clone(),
                            platform,
                        });
                        self.stage = Stage::Reading {
                            chosen,
                            issued: None,
                        };
                    }
                    None => {
                        if let Stage::Review { note, .. } = &mut self.stage {
                            *note = Some("There is no other platform to try.");
                        }
                    }
                }
                Exit::Stay
            }
            (Stage::Review { focus, preview, .. }, Action::Accept) => {
                if *focus == Choice::Safe || preview.blocked {
                    self.release(effects);
                    Exit::Close
                } else if preview.already_loaded {
                    self.release(effects);
                    Exit::Overview
                } else {
                    let handle = self.handle().cloned();
                    if let Some(handle) = handle {
                        effects.push(Effect::Commit {
                            handle: handle.clone(),
                        });
                        effects.push(Effect::Release { handle });
                    }
                    self.stage = Stage::Sending;
                    Exit::Sent
                }
            }
            (
                Stage::Reading { .. } | Stage::Stuck { .. } | Stage::Review { .. },
                Action::Cancel,
            ) => {
                self.release(effects);
                Exit::Close
            }
            (Stage::Reading { .. } | Stage::Stuck { .. }, Action::Accept) => {
                self.release(effects);
                Exit::Close
            }
            _ => Exit::Stay,
        }
    }

    pub fn on(&mut self, msg: UploadMsg, effects: &mut Vec<Effect>) {
        match msg {
            UploadMsg::Chosen { path, result } => {
                let wanted = matches!(
                    &self.stage,
                    Stage::Path { checking: Some(asked), .. } if *asked == path
                );
                match (wanted, result) {
                    (true, Ok(chosen)) => {
                        effects.push(Effect::Preview {
                            handle: chosen.handle.clone(),
                            platform: UploadPlatform::Auto,
                        });
                        self.stage = Stage::Reading {
                            chosen,
                            issued: None,
                        };
                    }
                    (true, Err(reason)) => {
                        if let Stage::Path {
                            checking, refusal, ..
                        } = &mut self.stage
                        {
                            *checking = None;
                            *refusal = Some(reason);
                        }
                    }
                    (false, Ok(chosen)) => effects.push(Effect::Release {
                        handle: chosen.handle,
                    }),
                    (false, Err(_)) => {}
                }
            }
            UploadMsg::Issued { handle, generation } => {
                if let Stage::Reading { chosen, issued } = &mut self.stage
                    && chosen.handle == handle
                    && issued.is_none()
                {
                    *issued = Some(generation);
                }
            }
            UploadMsg::Previewed {
                handle,
                generation,
                load,
            } => {
                let Stage::Reading { chosen, issued } = &self.stage else {
                    return;
                };
                if chosen.handle != handle || *issued != Some(generation) {
                    return;
                }
                let chosen = chosen.clone();
                self.stage = match *load {
                    Load::Ready(envelope) => Stage::Review {
                        chosen,
                        preview: Box::new(envelope.data),
                        focus: Choice::Safe,
                        note: None,
                    },
                    Load::Refused(say) => Stage::Stuck {
                        chosen,
                        text: say.text,
                    },
                    Load::Broken(text) => Stage::Stuck { chosen, text },
                    _ => Stage::Stuck {
                        chosen,
                        text: "The service answered something this screen does not read."
                            .to_owned(),
                    },
                };
            }
            UploadMsg::Lost(handle) => {
                if self.handle() == Some(&handle) {
                    let chosen = match &self.stage {
                        Stage::Reading { chosen, .. }
                        | Stage::Review { chosen, .. }
                        | Stage::Stuck { chosen, .. } => chosen.clone(),
                        _ => return,
                    };
                    self.stage = Stage::Stuck {
                        chosen,
                        text: LOST_NOTE.to_owned(),
                    };
                }
            }
        }
    }
}

#[cfg(kani)]
mod proofs;

fn cursor(ascii: bool) -> &'static str {
    if ascii { "_" } else { "▏" }
}

fn path_lines(
    model: &Model,
    input: &Input,
    refusal: Option<Rejection>,
    checking: bool,
    width: usize,
) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let shown = {
        let text = &input.text;
        let room = width.saturating_sub(4);
        let count = text.chars().count();
        if count > room {
            let tail: String = text.chars().skip(count - room).collect();
            tail
        } else {
            text.clone()
        }
    };
    let mut lines = vec![
        Line::from(Span::styled(
            "File path (drop a file on the terminal, or type it):",
            theme.text,
        )),
        Line::from(vec![
            Span::styled("> ", theme.accent),
            Span::styled(shown, bold(theme.text)),
            Span::styled(cursor(model.ascii), theme.accent),
        ]),
        Line::from(""),
    ];
    if checking {
        lines.push(Line::from(Span::styled(
            format!("{} looking at the file", model.spin()),
            theme.warn,
        )));
    } else if let Some(reason) = refusal {
        lines.push(Line::from(Span::styled(refusal_words(reason), theme.bad)));
    }
    lines
}

fn issue_lines(model: &Model, preview: &UploadPreview, width: usize) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let mut issues: Vec<_> = preview.quality.iter().collect();
    issues.sort_by_key(|issue| match issue.severity {
        IssueSeverity::Block => 0,
        IssueSeverity::Warn => 1,
        IssueSeverity::Info => 2,
    });
    issues
        .into_iter()
        .flat_map(|issue| {
            let (word, style) = match issue.severity {
                IssueSeverity::Block => ("blocked", bold(theme.bad)),
                IssueSeverity::Warn => ("warn", theme.warn),
                IssueSeverity::Info => ("info", theme.muted),
            };
            let text = format!("{word}: {}", issue.detail);
            text_lines(&text, width, style)
        })
        .collect()
}

fn platform_name(preview: &UploadPreview) -> String {
    let name = preview
        .platform_choices
        .iter()
        .find(|choice| choice.key == preview.platform)
        .map_or_else(|| preview.platform.clone(), |choice| choice.name.clone());
    if preview.platform_detected {
        format!("{name} (detected)")
    } else {
        format!("{name} (not detected from the headers)")
    }
}

fn other_platforms(preview: &UploadPreview) -> String {
    preview
        .platform_choices
        .iter()
        .filter(|choice| choice.key != preview.platform)
        .map(|choice| choice.name.as_str())
        .collect::<Vec<_>>()
        .join(", ")
}

fn wrapped_kv(
    model: &Model,
    key: &str,
    text: &str,
    room: usize,
    style: ratatui::style::Style,
) -> Vec<Line<'static>> {
    wrap(text, room)
        .into_iter()
        .enumerate()
        .map(|(n, line)| {
            let head = if n == 0 {
                left(key, crate::screens::LABEL)
            } else {
                " ".repeat(crate::screens::LABEL)
            };
            Line::from(vec![
                Span::styled(head, model.theme.muted),
                Span::styled(line, style),
            ])
        })
        .collect()
}

fn review_lines(
    model: &Model,
    preview: &UploadPreview,
    note: Option<&str>,
    width: usize,
) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let room = width.saturating_sub(14);
    let matched = preview
        .matched
        .iter()
        .map(|m| format!("{}={}", m.field, m.header))
        .collect::<Vec<_>>()
        .join("  ");
    let mut lines = vec![
        kv(
            theme,
            "platform",
            plain(
                ellipsis(&platform_name(preview), room, model.ascii),
                theme.text,
            ),
        ),
        Line::from(vec![
            Span::raw(" ".repeat(crate::screens::LABEL)),
            Span::styled(
                ellipsis(
                    &format!("p change: {}", other_platforms(preview)),
                    room,
                    model.ascii,
                ),
                theme.muted,
            ),
        ]),
        kv(
            theme,
            "taken on",
            plain(preview.known_at.to_string(), theme.text),
        ),
        kv(
            theme,
            "days",
            plain(
                format!("{} to {}", preview.first_day, preview.last_day),
                theme.text,
            ),
        ),
    ];
    lines.extend(wrapped_kv(model, "matched", &matched, room, theme.text));
    if !preview.breakdown.is_empty() {
        lines.push(kv(
            theme,
            "breakdown",
            plain(preview.breakdown.join(", "), theme.text),
        ));
    }
    let ignored = if preview.ignored_headers.is_empty() {
        "nothing".to_owned()
    } else {
        preview.ignored_headers.join(", ")
    };
    lines.extend(wrapped_kv(model, "ignored", &ignored, room, theme.muted));
    let issues = issue_lines(model, preview, width);
    if !issues.is_empty() {
        lines.push(Line::from(""));
        lines.extend(issues);
    }
    lines.push(Line::from(""));
    let style = if preview.blocked {
        bold(theme.bad)
    } else {
        bold(theme.text)
    };
    lines.extend(text_lines(&preview.say.text, width, style));
    if let Some(note) = note {
        lines.extend(text_lines(note, width, theme.warn));
    }
    lines
}

fn review_buttons(model: &Model, preview: &UploadPreview, focus: Choice) -> Line<'static> {
    if preview.blocked {
        buttons(model, "Reject", None, Choice::Safe)
    } else if preview.already_loaded {
        buttons(model, "Reject", Some("Open overview"), focus)
    } else {
        buttons(model, "Reject", Some("Upload"), focus)
    }
}

pub fn draw(model: &Model, upload: &Upload, frame: &mut Frame, rect: Rect) {
    let theme = &model.theme;
    let width = rect.width.saturating_sub(6) as usize;
    let (title, tone, body, foot) = match &upload.stage {
        Stage::Path {
            input,
            checking,
            refusal,
        } => (
            "1  choose a file".to_owned(),
            Tone::Normal,
            path_lines(model, input, *refusal, checking.is_some(), width),
            vec![
                Line::from(""),
                Line::from(Span::styled(" Enter preview   Esc cancel", theme.muted)),
            ],
        ),
        Stage::Reading { chosen, .. } => (
            format!("2  {}", chosen.name),
            Tone::Normal,
            vec![Line::from(Span::styled(
                format!("{} reading {}", model.spin(), chosen.name),
                theme.warn,
            ))],
            vec![Line::from(""), buttons(model, "Reject", None, Choice::Safe)],
        ),
        Stage::Stuck { chosen, text } => (
            format!("2  {}", chosen.name),
            Tone::Bad,
            text_lines(text, width, theme.bad),
            vec![Line::from(""), buttons(model, "Reject", None, Choice::Safe)],
        ),
        Stage::Review {
            chosen,
            preview,
            focus,
            note,
        } => {
            let tone = if preview.blocked {
                Tone::Bad
            } else {
                Tone::Normal
            };
            (
                format!(
                    "2  is this file read the way I meant?  {}, {} rows",
                    crate::text::keep_ends(&chosen.name, 24),
                    crate::text::group(preview.rows as f64)
                ),
                tone,
                review_lines(model, preview, *note, width),
                vec![Line::from(""), review_buttons(model, preview, *focus)],
            )
        }
        Stage::Sending => sending(model, width),
    };
    draw_frame(
        model,
        frame,
        rect,
        SheetFrame {
            title: &title,
            tone,
            body,
            foot,
        },
    );
}

fn sending(model: &Model, width: usize) -> (String, Tone, Vec<Line<'static>>, Vec<Line<'static>>) {
    let theme = &model.theme;
    let working = model
        .working
        .as_ref()
        .filter(|w| w.purpose == Purpose::Commit);
    let (tone, body, foot) = match working.map(|w| &w.load) {
        None | Some(Load::Loading) => (
            Tone::Normal,
            vec![Line::from(Span::styled(
                format!("{} sending the upload", model.spin()),
                theme.warn,
            ))],
            " Esc keep working",
        ),
        Some(Load::Computing(job)) => (
            Tone::Normal,
            [
                vec![Line::from(Span::styled(
                    format!("{} working", model.spin()),
                    theme.warn,
                ))],
                text_lines(&job.say.text, width, theme.text),
            ]
            .concat(),
            " Esc keep working",
        ),
        Some(Load::Ready(job)) => (
            Tone::Normal,
            text_lines(&job.say.text, width, bold(theme.good)),
            " Enter overview   Esc close",
        ),
        Some(Load::Failed { say, .. }) | Some(Load::Refused(say)) => (
            Tone::Bad,
            text_lines(&say.text, width, theme.bad),
            " Esc close",
        ),
        Some(Load::Broken(text)) => (Tone::Bad, text_lines(text, width, theme.bad), " Esc close"),
        Some(_) => (Tone::Normal, Vec::new(), " Esc close"),
    };
    (
        "3  uploading".to_owned(),
        tone,
        body,
        vec![Line::from(""), Line::from(Span::styled(foot, theme.muted))],
    )
}
