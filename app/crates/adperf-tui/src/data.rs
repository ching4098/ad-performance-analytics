use adperf_client::contract::{CapabilityRow, CapabilityRowAvailability, UploadRow};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;

use crate::layout::{Arrangement, inner};
use crate::model::{Hit, Load, Model, Panel};
use crate::screens::{bold, draw_panel, kv, list_block, marker, plain, text_lines, width_of};
use crate::text::{ellipsis, wrap};
use crate::widgets::{Tone, paint, row_style};

pub const ROW_HEIGHT: u16 = 2;

pub fn reasons(row: &CapabilityRow) -> Vec<&str> {
    match &row.availability {
        CapabilityRowAvailability::Supported(_) => Vec::new(),
        CapabilityRowAvailability::Unavailable(unavailable) => unavailable
            .reasons
            .iter()
            .map(|reason| reason.say.text.as_str())
            .collect(),
    }
}

pub fn is_ready(row: &CapabilityRow) -> bool {
    matches!(row.availability, CapabilityRowAvailability::Supported(_))
}

fn scope_words(row: &CapabilityRow) -> String {
    let level = row.scope.level.to_string();
    if row.scope.breakdown.is_empty() {
        format!("by {level}")
    } else {
        format!("by {level}, by {}", row.scope.breakdown)
    }
}

fn row_lines(
    model: &Model,
    row: &CapabilityRow,
    width: usize,
    selected: bool,
) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let mark = if selected {
        Span::styled(marker(model.ascii).to_string(), theme.accent)
    } else {
        Span::raw(" ")
    };
    let room = width.saturating_sub(4);
    let (status, style) = if is_ready(row) {
        ("ready".to_owned(), theme.good)
    } else {
        (reasons(row).join(" "), theme.muted)
    };
    vec![
        Line::from(vec![
            mark,
            Span::raw(" "),
            Span::styled(ellipsis(&row.title, room, model.ascii), bold(theme.text)),
        ]),
        Line::from(vec![
            Span::raw("   "),
            Span::styled(ellipsis(&status, room, model.ascii), style),
        ]),
    ]
}

fn detail_lines(model: &Model, row: &CapabilityRow, area: Rect) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let width = area.width.saturating_sub(2) as usize;
    let mut lines = text_lines(&row.title, width, bold(theme.text));
    lines.push(kv(theme, "scope", plain(scope_words(row), theme.text)));
    if is_ready(row) {
        lines.push(kv(theme, "needs", plain("ready", theme.good)));
        return lines;
    }
    if let CapabilityRowAvailability::Unavailable(unavailable) = &row.availability {
        for reason in &unavailable.reasons {
            lines.extend(text_lines(&reason.say.text, width, theme.text));
            for step in &reason.next_steps {
                lines.extend(
                    wrap(&format!("next: {}", step.label), width)
                        .into_iter()
                        .map(|line| Line::from(Span::styled(line, theme.muted))),
                );
            }
        }
    }
    lines
}

fn upload_line(model: &Model, row: &UploadRow, width: usize) -> Line<'static> {
    let theme = &model.theme;
    let tail = format!("  {}  {} rows", row.known_at, row.rows);
    let room = width.saturating_sub(tail.chars().count());
    Line::from(vec![
        Span::styled(ellipsis(&row.file, room, model.ascii), theme.text),
        Span::styled(tail, theme.muted),
    ])
}

fn upload_lines(model: &Model, width: usize, height: usize) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let say = |text: &str| text_lines(text, width, theme.muted);
    match &model.uploads {
        Load::Ready(envelope)
        | Load::Stale {
            answer: envelope, ..
        } => {
            let held = &envelope.data.uploads;
            let shown = if held.len() > height {
                height.saturating_sub(1)
            } else {
                held.len()
            };
            let mut lines: Vec<Line<'static>> = held
                .iter()
                .rev()
                .take(shown)
                .map(|row| upload_line(model, row, width))
                .collect();
            if held.len() > shown {
                lines.extend(say(&format!("{} more", held.len() - shown)));
            }
            lines
        }
        Load::Loading => say("loading"),
        Load::Empty(reason) => say(&reason.say.text),
        Load::Computing(job) | Load::Failed { job, .. } => say(&job.say.text),
        Load::Refused(refused) => say(&refused.text),
        Load::Broken(message) => say(message),
    }
}

pub fn draw_data(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.data.load.answer() else {
        return;
    };
    let rows = &envelope.data.capabilities;
    let theme = &model.theme;
    let cursor = model.data.cursor.min(rows.len().saturating_sub(1));
    let ready = rows.iter().filter(|row| is_ready(row)).count();
    list_block(
        model,
        frame,
        arr,
        Panel::Asks,
        "what you can ask",
        format!(" {ready} of {} ready ", rows.len()),
        None,
    );
    let width = arr
        .panel(Panel::Asks)
        .map_or(0, |rect| inner(rect).width as usize);
    for (index, rect) in &arr.rows {
        let Some(row) = rows.get(*index) else {
            continue;
        };
        let selected = *index == cursor;
        let hovered = model.hover == Some(Hit::Row(*index));
        paint(frame, *rect, row_style(theme, *index, selected, hovered));
        frame.render_widget(
            Paragraph::new(row_lines(model, row, width, selected)),
            *rect,
        );
    }
    let area = arr.panel(Panel::Detail).map_or(Rect::default(), inner);
    let detail = rows
        .get(cursor)
        .map_or_else(Vec::new, |row| detail_lines(model, row, area));
    draw_panel(
        model,
        frame,
        arr,
        Panel::Detail,
        "this question",
        Tone::Normal,
        detail,
    );
    let uploads = upload_lines(
        model,
        width_of(arr, Panel::Uploads),
        arr.panel(Panel::Uploads)
            .map_or(0, |rect| inner(rect).height as usize),
    );
    draw_panel(
        model,
        frame,
        arr,
        Panel::Uploads,
        "uploads",
        Tone::Normal,
        uploads,
    );
}
