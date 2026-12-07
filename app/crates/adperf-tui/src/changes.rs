use adperf_client::contract::ChangesPayload;
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;

use crate::layout::{self, Arrangement, inner};
use crate::model::{Hit, Model, Panel, Tile};
use crate::screens::{
    Face, bold, draw_panel, draw_tiles, head_row, kv, list_block, marker, plain, text_lines,
};
use crate::shapes::{self, Call, Change};
use crate::text::{ellipsis, group, left, right};
use crate::widgets::{Tone, paint, row_style, warn_mark};

pub(crate) fn face(model: &Model, data: &ChangesPayload, tile: Tile) -> Option<Face> {
    let theme = &model.theme;
    let shifts = data
        .campaigns
        .iter()
        .filter(|item| shapes::change(item).call == Call::Shift)
        .count();
    Some(match tile {
        Tile::Now => Face {
            title: "this window",
            style: theme.accent,
            value: group(data.total),
            sub: format!("{} to {}", data.window.start, data.window.end),
            tone: Tone::Normal,
        },
        Tile::Before => Face {
            title: "before",
            style: theme.text,
            value: group(data.total_before),
            sub: format!("{} to {}", data.before.start, data.before.end),
            tone: Tone::Normal,
        },
        Tile::Arriving => Face {
            title: "still to arrive",
            style: theme.text,
            value: group(data.still_to_arrive),
            sub: "not counted yet".to_owned(),
            tone: Tone::Normal,
        },
        Tile::Shifts => Face {
            title: "real shifts",
            style: if shifts > 0 { theme.warn } else { theme.muted },
            value: format!("{shifts} of {}", data.campaigns.len()),
            sub: "beyond normal variation".to_owned(),
            tone: Tone::Normal,
        },
        _ => return None,
    })
}

fn change_percent(change: &Change) -> String {
    shapes::percent(change.totals.prev, change.totals.cur)
        .map_or("-".to_owned(), |p| format!("{p:+}%"))
}

pub fn draw_changes(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.changes.load.answer() else {
        return;
    };
    let data = &envelope.data;
    let theme = &model.theme;
    draw_tiles(model, arr, frame);
    if let Some(rect) = arr.panel(Panel::Summary) {
        let lines = layout::summary_lines(data, rect.width)
            .into_iter()
            .map(|text| Line::from(Span::styled(text, theme.text)))
            .collect();
        draw_panel(
            model,
            frame,
            arr,
            Panel::Summary,
            "summary",
            Tone::Normal,
            lines,
        );
    }
    let changes = shapes::changes(data);
    let cursor = model.changes.cursor.min(changes.len().saturating_sub(1));
    list_block(
        model,
        frame,
        arr,
        Panel::Moves,
        "moves",
        format!(" {} compared ", changes.len()),
        None,
    );
    let name = changes
        .iter()
        .map(|change| change.subject.name.chars().count())
        .max()
        .unwrap_or(8)
        .clamp(8, 20);
    head_row(
        model,
        frame,
        arr,
        format!(
            "  {} {} {} {} {}",
            left("call", 9),
            left("campaign", name),
            right("now", 8),
            right("before", 8),
            right("change", 7)
        ),
    );
    for (index, rect) in &arr.rows {
        let Some(change) = changes.get(*index) else {
            continue;
        };
        let selected = *index == cursor;
        let hovered = model.hover == Some(Hit::Row(*index));
        paint(frame, *rect, row_style(theme, *index, selected, hovered));
        let mark = if selected {
            Span::styled(marker(model.ascii).to_string(), theme.accent)
        } else {
            Span::raw(" ")
        };
        let call_style = match change.call {
            Call::Shift => bold(theme.accent),
            Call::Steady => theme.muted,
            Call::TooEarly => theme.text,
        };
        let line = Line::from(vec![
            mark,
            Span::raw(" "),
            Span::styled(left(change.call.word(), 9), call_style),
            Span::raw(" "),
            Span::styled(left(&change.subject.name, name), bold(theme.text)),
            Span::styled(
                format!(" {}", right(&group(change.totals.cur), 8)),
                theme.text,
            ),
            Span::styled(
                format!(" {}", right(&group(change.totals.prev), 8)),
                theme.muted,
            ),
            Span::styled(
                format!(" {}", right(&change_percent(change), 7)),
                theme.text,
            ),
        ]);
        frame.render_widget(Paragraph::new(line), *rect);
    }
    let area = arr.panel(Panel::Detail).map_or(Rect::default(), inner);
    let (title, lines) = changes.get(cursor).map_or_else(
        || ("change".to_owned(), Vec::new()),
        |change| {
            (
                change.subject.name.clone(),
                detail_lines(model, change, area),
            )
        },
    );
    draw_panel(
        model,
        frame,
        arr,
        Panel::Detail,
        &title,
        Tone::Normal,
        lines,
    );
    if let Some(rect) = arr.panel(Panel::Missing) {
        let lines = layout::reason_lines(&data.unmet, rect.width)
            .into_iter()
            .map(|text| {
                Line::from(vec![
                    Span::styled(warn_mark(model.ascii).to_owned(), theme.warn),
                    Span::styled(
                        ellipsis(&text, rect.width.saturating_sub(6) as usize, model.ascii),
                        theme.text,
                    ),
                ])
            })
            .collect();
        draw_panel(
            model,
            frame,
            arr,
            Panel::Missing,
            &format!("missing data ({})", data.unmet.len()),
            Tone::Warn,
            lines,
        );
    }
}

fn detail_lines(model: &Model, change: &Change, area: Rect) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let width = area.width.saturating_sub(2) as usize;
    let compact = area.height < 12;
    let tight = area.height < 8;
    let mut lines = text_lines(&change.headline.text, width, bold(theme.text));
    if tight && lines.len() > 2 {
        let rest = lines[1..]
            .iter()
            .map(|line| line.to_string())
            .collect::<Vec<_>>()
            .join(" ");
        lines.truncate(1);
        lines.push(Line::from(Span::styled(
            ellipsis(&rest, width, model.ascii),
            bold(theme.text),
        )));
    }
    if !compact {
        lines.push(Line::from(""));
    }
    let call_style = match change.call {
        Call::Shift => bold(theme.accent),
        Call::Steady | Call::TooEarly => theme.text,
    };
    let mut call = vec![Span::styled(change.call.word().to_owned(), call_style)];
    if let Some(day) = &change.check_on {
        call.push(Span::styled(format!("  check on {day}"), theme.muted));
    }
    lines.push(kv(theme, "call", call));
    lines.push(kv(
        theme,
        "now, before",
        plain(
            format!(
                "{} against {}  {}",
                group(change.totals.cur),
                group(change.totals.prev),
                change_percent(change)
            ),
            theme.text,
        ),
    ));
    if !compact {
        lines.push(kv(
            theme,
            "80% range",
            plain(
                format!(
                    "{} to {}",
                    group(change.totals.range.lo),
                    group(change.totals.range.hi)
                ),
                theme.text,
            ),
        ));
        lines.push(kv(
            theme,
            "seen so far",
            plain(group(change.totals.seen), theme.text),
        ));
        lines.push(kv(
            theme,
            "noise",
            plain(
                format!(
                    "relative range {:.0}%, z {:+.1}",
                    change.noise.relative_range * 100.0,
                    change.noise.z
                ),
                theme.muted,
            ),
        ));
    }
    if !change.path.is_empty() {
        if !compact {
            lines.push(Line::from(""));
        }
        if !tight {
            lines.push(Line::from(Span::styled("where it came from", theme.muted)));
        }
        if tight {
            let joined = change
                .path
                .iter()
                .map(|step| step.text.as_str())
                .collect::<Vec<_>>()
                .join(" ");
            lines.push(Line::from(Span::styled(
                ellipsis(&joined, width, model.ascii),
                theme.text,
            )));
        } else {
            for step in change.path {
                lines.extend(text_lines(&step.text, width, theme.text));
            }
        }
    }
    lines
}
