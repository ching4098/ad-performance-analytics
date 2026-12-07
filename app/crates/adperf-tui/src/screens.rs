use adperf_client::contract::{
    CampaignRow, Estimated, FigureMetric, HomePayload, Pick, PickVerdict,
};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::style::{Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;

use crate::layout::{self, Arrangement, inner};
use crate::model::{Hit, Model, Panel, Screen, Tile};
use crate::text::{Glyphs, Seg, Spread, ellipsis, group, left, reveal, right, track, wrap};
use crate::theme::Theme;
use crate::widgets::{Tone, paint, panel, row_style, warn_mark};

pub const MARKER: char = '▌';
pub const MARKER_ASCII: char = '>';
const LABEL: usize = 14;

pub fn marker(ascii: bool) -> char {
    if ascii { MARKER_ASCII } else { MARKER }
}

pub fn figure(row: &CampaignRow, metric: FigureMetric) -> Option<&Estimated> {
    row.figures
        .iter()
        .find(|f| std::mem::discriminant(&f.metric) == std::mem::discriminant(&metric))
        .map(|f| &f.number)
}

pub fn legend_text(glyphs: &Glyphs) -> String {
    format!(
        "{} seen so far   {}{}{}{}{} 80% range, {} best estimate",
        glyphs.seen, glyphs.span, glyphs.span, glyphs.point, glyphs.span, glyphs.span, glyphs.point
    )
}

fn legend(theme: &Theme, glyphs: &Glyphs) -> Line<'static> {
    let g = |c: char, style: Style| Span::styled(c.to_string(), style);
    Line::from(vec![
        Span::raw(" "),
        g(glyphs.seen, theme.bar_seen),
        Span::styled(" seen so far  ", theme.muted),
        g(glyphs.span, theme.bar_span),
        g(glyphs.span, theme.bar_span),
        g(glyphs.point, theme.bar_point),
        g(glyphs.span, theme.bar_span),
        g(glyphs.span, theme.bar_span),
        Span::styled(" 80% range, ", theme.muted),
        g(glyphs.point, theme.bar_point),
        Span::styled(" best estimate ", theme.muted),
    ])
}

fn arrows(ascii: bool) -> (&'static str, &'static str) {
    if ascii { ("^", "v") } else { ("▲", "▼") }
}

fn signed(value: f64) -> String {
    let rounded = value.round() as i64;
    if rounded > 0 {
        format!("+{}", group(value))
    } else {
        group(value)
    }
}

fn percent_change(from: f64, to: f64) -> Option<i64> {
    (from > 0.0).then(|| ((to - from) / from * 100.0).round() as i64)
}

fn fit(
    mut lines: Vec<Line<'static>>,
    height: usize,
    theme: &Theme,
    ascii: bool,
) -> Vec<Line<'static>> {
    if lines.len() > height && height > 0 {
        lines.truncate(height);
        lines[height - 1] = Line::from(Span::styled(if ascii { "..." } else { "…" }, theme.muted));
    }
    lines
}

fn text_lines(text: &str, width: usize, style: Style) -> Vec<Line<'static>> {
    wrap(text, width)
        .into_iter()
        .map(|line| Line::from(Span::styled(line, style)))
        .collect()
}

fn kv(theme: &Theme, key: &str, mut value: Vec<Span<'static>>) -> Line<'static> {
    let mut spans = vec![Span::styled(left(key, LABEL), theme.muted)];
    spans.append(&mut value);
    Line::from(spans)
}

fn plain(text: impl Into<String>, style: Style) -> Vec<Span<'static>> {
    vec![Span::styled(text.into(), style)]
}

fn bold(style: Style) -> Style {
    style.add_modifier(Modifier::BOLD)
}

fn leading(home: &HomePayload) -> Option<(&CampaignRow, &Estimated)> {
    home.campaigns
        .iter()
        .filter_map(|row| figure(row, FigureMetric::Conversions).map(|f| (row, f)))
        .max_by(|a, b| a.1.value.point.total_cmp(&b.1.value.point))
}

fn draw_panel(
    model: &Model,
    frame: &mut Frame,
    arr: &Arrangement,
    which: Panel,
    title: &str,
    tone: Tone,
    lines: Vec<Line<'static>>,
) {
    let Some(rect) = arr.panel(which) else {
        return;
    };
    let hovered = model.hover == Some(Hit::Panel(which));
    let block = panel(model, title, model.focus == which || hovered, tone);
    let body = inner(rect);
    frame.render_widget(block, rect);
    let lines = fit(lines, body.height as usize, &model.theme, model.ascii);
    frame.render_widget(Paragraph::new(lines), padded(body));
}

fn padded(body: Rect) -> Rect {
    Rect::new(
        body.x.saturating_add(1),
        body.y,
        body.width.saturating_sub(2),
        body.height,
    )
}

fn width_of(arr: &Arrangement, which: Panel) -> usize {
    arr.panel(which)
        .map_or(0, |rect| inner(rect).width.saturating_sub(2) as usize)
}

pub fn draw_overview(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.overview.load.answer() else {
        return;
    };
    let home = &envelope.data;
    draw_tiles(model, home, arr, frame);
    draw_table(model, home, arr, frame);
    let cursor = model
        .overview
        .cursor
        .min(home.campaigns.len().saturating_sub(1));
    let selected = home.campaigns.get(cursor);
    let title = selected.map_or("selected".to_owned(), |row| {
        let sep = if model.ascii { "-" } else { "·" };
        format!("selected {sep} {}", row.subject.name)
    });
    let lines = selected.map_or_else(Vec::new, |row| {
        let area = arr.panel(Panel::Selected).map_or(Rect::default(), inner);
        selected_lines(model, row, area)
    });
    draw_panel(
        model,
        frame,
        arr,
        Panel::Selected,
        &title,
        Tone::Normal,
        lines,
    );
    draw_panel(
        model,
        frame,
        arr,
        Panel::NeedsYou,
        "needs you",
        Tone::Normal,
        needs_lines(model, home.waiting),
    );
    if !home.unavailable.is_empty() {
        let width = width_of(arr, Panel::Missing);
        let height = arr
            .panel(Panel::Missing)
            .map_or(0, |rect| inner(rect).height as usize);
        draw_panel(
            model,
            frame,
            arr,
            Panel::Missing,
            &format!("missing data ({})", home.unavailable.len()),
            Tone::Warn,
            missing_lines(model, home, width, height),
        );
    }
}

struct Face {
    title: &'static str,
    style: Style,
    value: String,
    sub: String,
    tone: Tone,
}

fn face(model: &Model, home: &HomePayload, tile: Tile) -> Face {
    let theme = &model.theme;
    let count_style = |n: i64| if n > 0 { theme.warn } else { theme.good };
    match tile {
        Tile::Campaigns => Face {
            title: "campaigns",
            style: theme.accent,
            value: if home.total == 0 {
                "none yet".to_owned()
            } else {
                format!("{} of {}", home.campaigns.len(), home.total)
            },
            sub: "read by the engine".to_owned(),
            tone: Tone::Normal,
        },
        Tile::Leading => match leading(home) {
            Some((row, f)) => Face {
                title: "leading",
                style: theme.text,
                value: row.subject.name.clone(),
                sub: format!("about {} conversions", group(f.value.point)),
                tone: Tone::Normal,
            },
            None => Face {
                title: "leading",
                style: theme.muted,
                value: "-".to_owned(),
                sub: "no estimates yet".to_owned(),
                tone: Tone::Normal,
            },
        },
        Tile::NeedsYou => Face {
            title: "needs you",
            style: count_style(home.waiting),
            value: home.waiting.to_string(),
            sub: if home.waiting > 0 {
                "recommendations"
            } else {
                "nothing waits"
            }
            .to_owned(),
            tone: Tone::Normal,
        },
        Tile::Missing => {
            let n = home.unavailable.len() as i64;
            Face {
                title: "missing data",
                style: count_style(n),
                value: n.to_string(),
                sub: if n > 0 {
                    "analyses unavailable"
                } else {
                    "every analysis ran"
                }
                .to_owned(),
                tone: if n > 0 { Tone::Warn } else { Tone::Normal },
            }
        }
    }
}

fn draw_tiles(model: &Model, home: &HomePayload, arr: &Arrangement, frame: &mut Frame) {
    let theme = &model.theme;
    for (tile, rect) in &arr.tiles {
        let face = face(model, home, *tile);
        let lit = model.hover == Some(Hit::Tile(*tile)) || model.note == Some(*tile);
        let block = panel(model, face.title, lit, face.tone).style(theme.raised);
        let body = inner(*rect);
        frame.render_widget(block, *rect);
        let lines = vec![
            Line::from(Span::styled(face.value, bold(face.style))),
            Line::from(Span::styled(face.sub, theme.muted)),
        ];
        frame.render_widget(Paragraph::new(lines), padded(body));
    }
}

struct Columns {
    name: usize,
    bar: usize,
    cost: bool,
}

fn columns(width: usize, name: usize) -> Columns {
    let fixed = |cost: bool| 2 + name + 1 + 8 + 2 + 2 + 7 + if cost { 11 } else { 0 };
    let cost = width >= fixed(true) + 16;
    Columns {
        name,
        bar: width.saturating_sub(fixed(cost)).max(4),
        cost,
    }
}

fn bar_spans(model: &Model, cells: &[Seg]) -> Vec<Span<'static>> {
    let theme = &model.theme;
    let glyphs = Glyphs::pick(model.ascii);
    cells
        .iter()
        .map(|seg| match seg {
            Seg::Seen => Span::styled(glyphs.seen.to_string(), theme.bar_seen),
            Seg::Gap => Span::styled(glyphs.gap.to_string(), theme.bar_gap),
            Seg::Range => Span::styled(glyphs.span.to_string(), theme.bar_span),
            Seg::Point => Span::styled(glyphs.point.to_string(), theme.bar_point),
            Seg::Blank => Span::raw(" "),
        })
        .collect()
}

fn cost_span(model: &Model, cpa: Option<&Estimated>) -> Span<'static> {
    let theme = &model.theme;
    let (up, down) = arrows(model.ascii);
    match cpa {
        None => Span::styled(right("-", 10), theme.muted),
        Some(f) => {
            let (arrow, style) = if f.value.point < f.so_far {
                (down, theme.good)
            } else if f.value.point > f.so_far {
                (up, theme.bad)
            } else {
                (" ", theme.text)
            };
            Span::styled(right(&format!("{arrow} {:.2}", f.value.point), 10), style)
        }
    }
}

fn draw_table(model: &Model, home: &HomePayload, arr: &Arrangement, frame: &mut Frame) {
    let theme = &model.theme;
    let Some(table) = arr.panel(Panel::Campaigns) else {
        return;
    };
    let glyphs = Glyphs::pick(model.ascii);
    let count = home.campaigns.len();
    let lit = model.focus == Panel::Campaigns || model.hover == Some(Hit::Panel(Panel::Campaigns));
    let block = panel(model, "campaigns", lit, Tone::Normal)
        .title(
            Line::from(Span::styled(
                if home.total == 0 {
                    String::new()
                } else {
                    format!(" {count} of {} ", home.total)
                },
                theme.muted,
            ))
            .right_aligned(),
        )
        .title_bottom(legend(theme, &glyphs));
    frame.render_widget(block, table);
    let body = inner(table);
    let name = home
        .campaigns
        .iter()
        .map(|row| row.subject.name.chars().count())
        .max()
        .unwrap_or(8)
        .clamp(8, 24);
    let cols = columns(body.width as usize, name);
    let scale = home
        .campaigns
        .iter()
        .filter_map(|row| figure(row, FigureMetric::Conversions))
        .map(|f| f.value.hi.max(f.so_far))
        .fold(0.0, f64::max);
    if let Some(head) = arr.head {
        let mut text = format!(
            "  {} {}  {}  {}",
            left("campaign", cols.name),
            right("so far", 8),
            left("range (80%)", cols.bar),
            right("conv.", 7)
        );
        if cols.cost {
            text.push_str(&format!(" {}", right("cost/conv.", 10)));
        }
        let style = if model.hover == Some(Hit::Head) {
            theme.accent
        } else {
            theme.accent_dim
        };
        frame.render_widget(Paragraph::new(Span::styled(text, style)), head);
    }
    let cursor = model.overview.cursor.min(count.saturating_sub(1));
    let grown = model.grow(Screen::Overview);
    for (index, rect) in &arr.rows {
        let Some(row) = home.campaigns.get(*index) else {
            continue;
        };
        let selected = *index == cursor;
        let hovered = model.hover == Some(Hit::Row(*index));
        paint(frame, *rect, row_style(theme, *index, selected, hovered));
        let conv = figure(row, FigureMetric::Conversions);
        let mut cells = conv.map_or(vec![Seg::Blank; cols.bar], |f| {
            track(
                &Spread {
                    so_far: f.so_far,
                    lo: f.value.lo,
                    point: f.value.point,
                    hi: f.value.hi,
                },
                scale,
                cols.bar,
            )
        });
        reveal(&mut cells, grown);
        let mark = if selected {
            Span::styled(marker(model.ascii).to_string(), theme.accent)
        } else {
            Span::raw(" ")
        };
        let so_far = conv.map_or("-".to_owned(), |f| group(f.so_far));
        let point = conv.map_or("-".to_owned(), |f| group(f.value.point));
        let mut spans = vec![
            mark,
            Span::raw(" "),
            Span::styled(left(&row.subject.name, cols.name), bold(theme.text)),
            Span::styled(format!(" {}  ", right(&so_far, 8)), theme.muted),
        ];
        spans.extend(bar_spans(model, &cells));
        spans.push(Span::styled(format!("  {}", right(&point, 7)), theme.text));
        if cols.cost {
            spans.push(Span::raw(" "));
            spans.push(cost_span(model, figure(row, FigureMetric::Cpa)));
        }
        frame.render_widget(Paragraph::new(Line::from(spans)), *rect);
    }
}

fn selected_lines(model: &Model, row: &CampaignRow, area: Rect) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let width = area.width.saturating_sub(2) as usize;
    let height = area.height as usize;
    let (up, down) = arrows(model.ascii);
    let conv = figure(row, FigureMetric::Conversions);
    let cpa = figure(row, FigureMetric::Cpa);
    let sentence = conv.map_or_else(|| row.subject.name.clone(), |f| f.say.text.clone());
    let compact = height < 9;
    let mut lines = text_lines(&sentence, width, theme.text);
    if compact {
        lines.truncate(height.saturating_sub(3).max(1));
    } else {
        lines.push(Line::from(""));
    }
    let Some(f) = conv else {
        return lines;
    };
    let to_come = f.value.point - f.so_far;
    let (arrow, style) = if to_come >= 0.0 {
        (up, theme.good)
    } else {
        (down, theme.bad)
    };
    let cost = cpa.map(|c| {
        let (mark, style) = match percent_change(c.so_far, c.value.point) {
            Some(p) if p < 0 => (format!("{down} {p:+}% "), theme.good),
            Some(p) if p > 0 => (format!("{up} {p:+}% "), theme.bad),
            _ => (String::new(), theme.muted),
        };
        (c, mark, style)
    });
    let flags = f
        .flags
        .iter()
        .map(ToString::to_string)
        .collect::<Vec<_>>()
        .join(", ");
    if compact {
        let mut first = plain(
            format!(
                "so far {}  best estimate {} ",
                group(f.so_far),
                group(f.value.point)
            ),
            theme.text,
        );
        first.push(Span::styled(
            format!("{arrow} {} to come  ", signed(to_come)),
            style,
        ));
        first.push(Span::styled(
            format!("80% range {} to {}", group(f.value.lo), group(f.value.hi)),
            theme.muted,
        ));
        lines.push(Line::from(first));
        if let Some((c, mark, style)) = &cost {
            lines.push(Line::from(vec![
                Span::styled(format!("cost/conv. {:.2} ", c.value.point), theme.text),
                Span::styled(mark.clone(), *style),
                Span::styled(format!("vs {:.2} so far", c.so_far), theme.muted),
            ]));
        }
        let mut last = format!("settles {}", f.resolves_on);
        if !flags.is_empty() {
            last.push_str(&format!("  {flags}"));
        }
        lines.push(Line::from(Span::styled(
            ellipsis(&last, width, model.ascii),
            theme.muted,
        )));
        return lines;
    }
    lines.push(kv(theme, "so far", plain(group(f.so_far), theme.text)));
    lines.push(kv(
        theme,
        "best estimate",
        vec![
            Span::styled(format!("{}  ", group(f.value.point)), bold(theme.text)),
            Span::styled(format!("{arrow} {} to come", signed(to_come)), style),
        ],
    ));
    lines.push(kv(
        theme,
        "80% range",
        plain(
            format!("{} to {}", group(f.value.lo), group(f.value.hi)),
            theme.text,
        ),
    ));
    if let Some((c, mark, style)) = cost {
        lines.push(kv(
            theme,
            "cost/conv.",
            plain(format!("{:.2}", c.value.point), bold(theme.text)),
        ));
        lines.push(Line::from(vec![
            Span::raw(" ".repeat(LABEL)),
            Span::styled(mark, style),
            Span::styled(format!("vs {:.2} so far", c.so_far), theme.muted),
        ]));
    }
    lines.push(kv(
        theme,
        "settles",
        plain(f.resolves_on.to_string(), theme.text),
    ));
    if !flags.is_empty() {
        lines.push(kv(theme, "flags", plain(flags, theme.warn)));
    }
    lines
}

fn needs_lines(model: &Model, waiting: i64) -> Vec<Line<'static>> {
    let theme = &model.theme;
    if waiting == 0 {
        return vec![
            Line::from(Span::styled("nothing waits on you.", bold(theme.good))),
            Line::from(Span::styled("all caught up.", theme.muted)),
        ];
    }
    let noun = if waiting == 1 {
        "recommendation"
    } else {
        "recommendations"
    };
    vec![
        Line::from(Span::styled(format!("{waiting} {noun}"), bold(theme.warn))),
        Line::from(Span::styled("waiting on you.", theme.muted)),
    ]
}

fn missing_lines(
    model: &Model,
    home: &HomePayload,
    width: usize,
    height: usize,
) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let mut lines = Vec::new();
    let needed: usize = home
        .unavailable
        .iter()
        .map(|g| {
            1 + g
                .reasons
                .iter()
                .map(|r| wrap(&r.say.text, width.saturating_sub(2)).len())
                .sum::<usize>()
        })
        .sum();
    if needed > height {
        for group in &home.unavailable {
            let reason = group.reasons.first().map_or("", |r| r.say.text.as_str());
            let text = ellipsis(
                &format!("{}: {reason}", group.title),
                width.saturating_sub(2),
                model.ascii,
            );
            lines.push(Line::from(vec![
                Span::styled(warn_mark(model.ascii).to_owned(), theme.warn),
                Span::styled(text, theme.text),
            ]));
        }
        return lines;
    }
    for group in &home.unavailable {
        lines.push(Line::from(vec![
            Span::styled(warn_mark(model.ascii).to_owned(), theme.warn),
            Span::styled(
                ellipsis(&group.title, width.saturating_sub(2), model.ascii),
                bold(theme.text),
            ),
        ]));
        for reason in &group.reasons {
            for line in wrap(&reason.say.text, width.saturating_sub(2)) {
                lines.push(Line::from(Span::styled(format!("  {line}"), theme.muted)));
            }
        }
    }
    lines
}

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

pub fn tooltip(model: &Model, screen: Screen, index: usize) -> Option<String> {
    match screen {
        Screen::Overview => {
            let home = model.overview.load.answer()?;
            let row = home.data.campaigns.get(index)?;
            Some(
                figure(row, FigureMetric::Conversions)
                    .map_or_else(|| row.subject.name.clone(), |f| f.say.text.clone()),
            )
        }
        Screen::Brief => {
            let brief = model.brief.load.answer()?;
            Some(brief.data.items.get(index)?.effect.say.text.clone())
        }
    }
}
