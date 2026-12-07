use adperf_client::contract::{Pick, PickVerdict};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;

use crate::layout::{self, Arrangement, inner};
use crate::model::{Hit, Model, Panel};
use crate::screens::*;
use crate::text::{Glyphs, ellipsis, group, left, wrap};
use crate::widgets::{Tone, paint, row_style};

pub fn draw_brief(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.brief.load.answer() else {
        return;
    };
    let brief = &envelope.data;
    let theme = &model.theme;
    let sep = if model.ascii { "-" } else { "·" };
    let cursor = model.brief.cursor.min(brief.items.len().saturating_sub(1));
    let rows = if brief.items.is_empty() {
        vec![Line::from(Span::styled(
            "nothing to change today.",
            theme.muted,
        ))]
    } else {
        Vec::new()
    };
    draw_panel(
        model,
        frame,
        arr,
        Panel::Today,
        &format!(
            "today {sep} {} shown, {} held back",
            brief.items.len(),
            brief.held_back
        ),
        Tone::Normal,
        rows,
    );
    draw_pick_rows(model, brief, arr, frame, cursor);
    let area = arr.panel(Panel::Detail).map_or(Rect::default(), inner);
    let detail = brief
        .items
        .get(cursor)
        .map_or_else(Vec::new, |pick| detail_lines(model, pick, area));
    draw_panel(
        model,
        frame,
        arr,
        Panel::Detail,
        &format!("recommendation {}", cursor + 1),
        Tone::Normal,
        detail,
    );
    if let Some(rect) = arr.panel(Panel::FollowUps) {
        let lines = layout::follow_up_lines(brief, rect.width)
            .into_iter()
            .map(|(index, first, text)| {
                let held = brief.follow_ups.get(index).is_some_and(|f| f.held);
                let (glyph, style) = match (held, model.ascii) {
                    (true, false) => ("✓ ", theme.good),
                    (true, true) => ("+ ", theme.good),
                    (false, false) => ("✕ ", theme.bad),
                    (false, true) => ("x ", theme.bad),
                };
                let lead = if first {
                    Span::styled(glyph.to_owned(), bold(style))
                } else {
                    Span::raw("  ")
                };
                Line::from(vec![lead, Span::styled(text, theme.text)])
            })
            .collect();
        draw_panel(
            model,
            frame,
            arr,
            Panel::FollowUps,
            "how earlier advice went",
            Tone::Normal,
            lines,
        );
    }
    if let Some(rect) = arr.panel(Panel::Notes) {
        let lines = layout::note_lines(brief, rect.width)
            .into_iter()
            .map(|text| Line::from(Span::styled(text, theme.muted)))
            .collect();
        draw_panel(
            model,
            frame,
            arr,
            Panel::Notes,
            "notes",
            Tone::Normal,
            lines,
        );
    }
}

fn draw_pick_rows(
    model: &Model,
    brief: &adperf_client::contract::BriefPayload,
    arr: &Arrangement,
    frame: &mut Frame,
    cursor: usize,
) {
    let theme = &model.theme;
    for (index, rect) in &arr.rows {
        let Some(item) = brief.items.get(*index) else {
            continue;
        };
        let selected = *index == cursor;
        let hovered = model.hover == Some(Hit::Row(*index));
        paint(frame, *rect, row_style(theme, *index, selected, hovered));
        let width = rect.width.saturating_sub(5) as usize;
        let mut wrapped = wrap(&item.say.text, width);
        if wrapped.len() > 2 {
            let rest = wrapped[1..].join(" ");
            wrapped.truncate(1);
            wrapped.push(ellipsis(&rest, width, model.ascii));
        }
        let lines: Vec<Line<'static>> = wrapped
            .into_iter()
            .enumerate()
            .map(|(n, text)| {
                let mark = if selected {
                    Span::styled(marker(model.ascii).to_string(), theme.accent)
                } else {
                    Span::raw(" ")
                };
                let number = if n == 0 {
                    format!(" {:<2} ", index + 1)
                } else {
                    "    ".to_owned()
                };
                let body = if n == 0 {
                    bold(theme.text)
                } else {
                    theme.muted
                };
                Line::from(vec![
                    mark,
                    Span::styled(number, theme.muted),
                    Span::styled(text, body),
                ])
            })
            .collect();
        frame.render_widget(Paragraph::new(lines), *rect);
    }
}

fn detail_lines(model: &Model, pick: &Pick, area: Rect) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let width = area.width.saturating_sub(2) as usize;
    let mut lines = text_lines(&pick.say.text, width, bold(theme.text));
    lines.push(Line::from(""));
    lines.extend(text_lines(&pick.effect.say.text, width, theme.text));
    lines.push(Line::from(""));
    let glyphs = Glyphs::pick(model.ascii);
    let cells = 12usize;
    let filled = (pick.confidence.value.clamp(0.0, 1.0) * cells as f64).round() as usize;
    let tone = if pick.confidence.value >= 0.8 {
        theme.good
    } else {
        theme.warn
    };
    lines.push(Line::from(vec![
        Span::styled(left("confidence", LABEL.min(11)), theme.muted),
        Span::styled(glyphs.seen.to_string().repeat(filled), tone),
        Span::styled(glyphs.gap.to_string().repeat(cells - filled), theme.bar_gap),
    ]));
    lines.extend(text_lines(&pick.confidence.say.text, width, theme.muted));
    lines.push(Line::from(""));
    lines.push(kv(
        theme,
        "volume",
        plain(
            format!("{} {}", group(pick.volume.amount), pick.volume.unit),
            theme.text,
        ),
    ));
    let side = |side: &adperf_client::contract::PickSide| {
        format!(
            "{} = {}",
            side.segment.breakdown,
            side.segment.values.join(", ")
        )
    };
    lines.push(kv(theme, "favour", plain(side(&pick.favoured), theme.good)));
    lines.push(kv(theme, "over", plain(side(&pick.other), theme.text)));
    let (word, style) = match pick.verdict {
        PickVerdict::Pending => ("pending", theme.warn),
        PickVerdict::Approved => ("approved", theme.good),
        PickVerdict::Rejected => ("rejected", theme.bad),
    };
    lines.push(kv(theme, "verdict", plain(word, bold(style))));
    lines
}
