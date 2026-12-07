use adperf_client::contract::{
    CampaignPayload, FigureMetric, RankedClaim, RecVerdict, SegmentCut, SegmentCutLead,
};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::style::Modifier;
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;

use crate::layout::{self, Arrangement, inner};
use crate::model::{Hit, Model, Panel, Screen, Tile};
use crate::screens::{
    Face, Look, bar_spans, bold, columns, draw_panel, draw_tiles, estimate_line, estimate_lines,
    figure, head_row, head_text, kv, legend, list_block, marker, missing_lines, plain,
    range_legend, scale_of, text_lines, width_of,
};
use crate::shapes::{self, Horizon};
use crate::text::{Glyphs, Spread, ellipsis, group, left, reveal, right, track};
use crate::widgets::{Tone, paint, row_style};

pub(crate) fn face(model: &Model, data: &CampaignPayload, tile: Tile) -> Option<Face> {
    let theme = &model.theme;
    let conv = figure(&data.figures, FigureMetric::Conversions);
    let cpa = figure(&data.figures, FigureMetric::Cpa);
    let none = |title| Face {
        title,
        style: theme.muted,
        value: "-".to_owned(),
        sub: "no estimate yet".to_owned(),
        tone: Tone::Normal,
    };
    Some(match tile {
        Tile::SoFar => conv.map_or_else(
            || none("so far"),
            |f| Face {
                title: "so far",
                style: theme.text,
                value: group(f.so_far),
                sub: "counted up to now".to_owned(),
                tone: Tone::Normal,
            },
        ),
        Tile::Estimate => conv.map_or_else(
            || none("best estimate"),
            |f| Face {
                title: "best estimate",
                style: theme.accent,
                value: group(f.value.point),
                sub: format!("settles {}", f.resolves_on),
                tone: Tone::Normal,
            },
        ),
        Tile::Range => conv.map_or_else(
            || none("80% range"),
            |f| Face {
                title: "80% range",
                style: theme.text,
                value: format!("{} to {}", group(f.value.lo), group(f.value.hi)),
                sub: "where it should land".to_owned(),
                tone: Tone::Normal,
            },
        ),
        Tile::Cost => cpa.map_or_else(
            || none("cost/conv."),
            |f| Face {
                title: "cost/conv.",
                style: theme.text,
                value: format!("{:.2}", f.value.point),
                sub: format!("vs {:.2} so far", f.so_far),
                tone: Tone::Normal,
            },
        ),
        _ => return None,
    })
}

fn draw_strip(model: &Model, arr: &Arrangement, frame: &mut Frame, labels: &[String]) {
    let theme = &model.theme;
    let Some(row) = arr.strip else {
        return;
    };
    frame.render_widget(
        Paragraph::new(Span::styled(
            layout::strip_name(model),
            theme.accent.add_modifier(Modifier::BOLD),
        )),
        row,
    );
    let pill = |active: bool, hovered: bool| {
        if active {
            theme.pill
        } else if hovered {
            theme.text.patch(theme.hover)
        } else {
            theme.muted
        }
    };
    for (screen, rect) in &arr.sections {
        let style = pill(
            *screen == model.screen,
            model.hover == Some(Hit::Section(*screen)),
        );
        frame.render_widget(
            Paragraph::new(Span::styled(layout::section_label(*screen), style)),
            *rect,
        );
    }
    for (index, rect) in &arr.horizons {
        let Some(label) = labels.get(*index) else {
            continue;
        };
        let style = pill(
            *index == model.horizon(),
            model.hover == Some(Hit::Horizon(*index)),
        );
        frame.render_widget(
            Paragraph::new(Span::styled(layout::horizon_label(label), style)),
            *rect,
        );
    }
}

pub fn draw_campaign(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.campaign.load.answer() else {
        return;
    };
    let data = &envelope.data;
    let theme = &model.theme;
    let horizons = shapes::horizons(data);
    let labels: Vec<String> = horizons.iter().map(Horizon::label).collect();
    draw_strip(model, arr, frame, &labels);
    if let Some(rect) = arr.headline {
        let lines = layout::headline_lines(data, rect.width)
            .into_iter()
            .map(|text| Line::from(Span::styled(format!(" {text}"), theme.text)))
            .collect::<Vec<_>>();
        frame.render_widget(Paragraph::new(lines), rect);
    }
    draw_tiles(model, arr, frame);
    let Some(shown) = horizons.get(model.horizon()) else {
        return;
    };
    let days = shapes::days(data, model.horizon());
    let cursor = model.campaign.cursor.min(days.len().saturating_sub(1));
    let area = arr.panel(Panel::Detail).map_or(Rect::default(), inner);
    match shown {
        Horizon::Open(group_of_days) => {
            let glyphs = Glyphs::pick(model.ascii);
            list_block(
                model,
                frame,
                arr,
                Panel::Days,
                &group_of_days.title,
                format!(" {} days ", days.len()),
                Some(legend(theme, &glyphs)),
            );
            let width = arr
                .panel(Panel::Days)
                .map_or(0, |rect| inner(rect).width as usize);
            let cols = columns(width, 10, false);
            head_row(model, frame, arr, head_text("day", "conv.", &cols));
            let scale = scale_of(days.iter().map(|day| &day.number));
            let grown = model.grow(Screen::Campaign);
            for (index, rect) in &arr.rows {
                let Some(day) = days.get(*index) else {
                    continue;
                };
                let selected = *index == cursor;
                let hovered = model.hover == Some(Hit::Row(*index));
                paint(frame, *rect, row_style(theme, *index, selected, hovered));
                let line = estimate_line(
                    model,
                    &day.day.to_string(),
                    &cols,
                    Some(&day.number),
                    None,
                    Look {
                        scale,
                        grown,
                        selected,
                    },
                );
                frame.render_widget(Paragraph::new(line), *rect);
            }
            let (title, lines) = days.get(cursor).map_or_else(
                || ("day".to_owned(), Vec::new()),
                |day| {
                    (
                        format!("day {}", day.day),
                        estimate_lines(model, &day.number.say.text, Some(&day.number), None, area),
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
        }
        Horizon::Closed(closed) => {
            let width = width_of(arr, Panel::Days);
            let mut lines = vec![Line::from(Span::styled(
                closed.title.clone(),
                bold(theme.text),
            ))];
            for reason in &closed.reasons {
                lines.push(Line::from(""));
                lines.extend(text_lines(&reason.say.text, width, theme.muted));
            }
            draw_panel(
                model,
                frame,
                arr,
                Panel::Days,
                &format!("{} is not available", shown.label()),
                Tone::Warn,
                lines,
            );
            let mut steps = Vec::new();
            for reason in &closed.reasons {
                for step in &reason.next_steps {
                    steps.extend(text_lines(
                        &step.label,
                        area.width.saturating_sub(2) as usize,
                        theme.text,
                    ));
                }
            }
            draw_panel(
                model,
                frame,
                arr,
                Panel::Detail,
                "what it needs",
                Tone::Normal,
                steps,
            );
        }
    }
}

struct Cols {
    name: usize,
    metric: usize,
    bar: usize,
}

fn segment_columns(width: usize, name: usize, metric: usize) -> Cols {
    Cols {
        name,
        metric,
        bar: width.saturating_sub(5 + name + 3 + metric + 10).max(4),
    }
}

fn cut_scale(cut: &SegmentCut) -> f64 {
    cut.ranked.iter().map(|c| c.value.hi).fold(0.0, f64::max)
}

pub fn draw_segments(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.segments.load.answer() else {
        return;
    };
    let data = &envelope.data;
    let theme = &model.theme;
    draw_strip(model, arr, frame, &[]);
    let ranked = shapes::ranking(data);
    let cursor = model.segments.cursor.min(ranked.len().saturating_sub(1));
    let glyphs = Glyphs::pick(model.ascii);
    list_block(
        model,
        frame,
        arr,
        Panel::Ranking,
        "ranking",
        format!(" {} ranked ", ranked.len()),
        Some(range_legend(theme, &glyphs)),
    );
    let width = arr
        .panel(Panel::Ranking)
        .map_or(0, |rect| inner(rect).width as usize);
    let name = ranked
        .iter()
        .map(|(_, claim)| shapes::segment_text(claim).chars().count())
        .max()
        .unwrap_or(8)
        .clamp(8, 24);
    let metric = ranked
        .iter()
        .map(|(_, claim)| claim.metric.to_string().chars().count())
        .max()
        .unwrap_or(6)
        .max(6);
    let cols = segment_columns(width, name, metric);
    head_row(
        model,
        frame,
        arr,
        format!(
            "  {} {} {}  {}  {}",
            right("#", 2),
            left("segment", cols.name),
            left("metric", cols.metric),
            left("range (80%)", cols.bar),
            right("value", 8)
        ),
    );
    let grown = model.grow(Screen::Segments);
    for (index, rect) in &arr.rows {
        let Some((cut, claim)) = ranked.get(*index) else {
            continue;
        };
        let selected = *index == cursor;
        let hovered = model.hover == Some(Hit::Row(*index));
        paint(frame, *rect, row_style(theme, *index, selected, hovered));
        let mut cells = track(
            &Spread {
                so_far: 0.0,
                lo: claim.value.lo,
                point: claim.value.point,
                hi: claim.value.hi,
            },
            cut_scale(cut),
            cols.bar,
        );
        reveal(&mut cells, grown);
        let mark = if selected {
            Span::styled(marker(model.ascii).to_string(), theme.accent)
        } else {
            Span::raw(" ")
        };
        let mut spans = vec![
            mark,
            Span::styled(
                format!(" {} ", right(&claim.rank.to_string(), 2)),
                theme.muted,
            ),
            Span::styled(
                left(&shapes::segment_text(claim), cols.name),
                bold(theme.text),
            ),
            Span::styled(
                format!(" {} ", left(&claim.metric.to_string(), cols.metric)),
                theme.muted,
            ),
            Span::raw(" "),
        ];
        spans.extend(bar_spans(model, &cells));
        spans.push(Span::styled(
            format!(
                "  {}",
                right(&shapes::metric_text(claim.metric, claim.value.point), 8)
            ),
            theme.text,
        ));
        frame.render_widget(Paragraph::new(Line::from(spans)), *rect);
    }
    let area = arr.panel(Panel::Detail).map_or(Rect::default(), inner);
    let (title, lines) = ranked.get(cursor).map_or_else(
        || {
            (
                "segment".to_owned(),
                vec![Line::from(Span::styled(
                    "nothing is ranked yet.",
                    theme.muted,
                ))],
            )
        },
        |(cut, claim)| {
            (
                shapes::segment_text(claim),
                detail_lines(model, cut, claim, area),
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
        let height = inner(rect).height as usize;
        draw_panel(
            model,
            frame,
            arr,
            Panel::Missing,
            &format!("missing data ({})", data.unavailable.len()),
            Tone::Warn,
            missing_lines(
                model,
                &data.unavailable,
                width_of(arr, Panel::Missing),
                height,
            ),
        );
    }
}

fn lead_lines(model: &Model, cut: &SegmentCut, width: usize, compact: bool) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let (word, text, verdict) = match &cut.lead {
        SegmentCutLead::Clear(clear) => (
            "clear",
            clear.rec.say.text.clone(),
            Some(match clear.rec.verdict {
                RecVerdict::Pending => ("pending", theme.warn),
                RecVerdict::Approved => ("approved", theme.good),
                RecVerdict::Rejected => ("rejected", theme.bad),
            }),
        ),
        SegmentCutLead::Unclear(unclear) => ("unclear", unclear.say.text.clone(), None),
    };
    let mut head = vec![Span::styled(word.to_owned(), bold(theme.text))];
    if let Some((verdict, style)) = verdict {
        head.push(Span::styled(format!("  {verdict}"), bold(style)));
    }
    let mut lines = vec![kv(theme, "lead", head)];
    if compact {
        lines.push(Line::from(Span::styled(
            ellipsis(&text, width, model.ascii),
            theme.muted,
        )));
    } else {
        lines.extend(text_lines(&text, width, theme.muted));
    }
    lines
}

fn detail_lines(
    model: &Model,
    cut: &SegmentCut,
    claim: &RankedClaim,
    area: Rect,
) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let width = area.width.saturating_sub(2) as usize;
    let compact = area.height < 11;
    let mut lines = text_lines(&claim.say.text, width, bold(theme.text));
    if !compact {
        lines.push(Line::from(""));
    }
    let metric = claim.metric;
    lines.push(kv(
        theme,
        "value",
        plain(
            format!(
                "{}  80% range {} to {}",
                shapes::metric_text(metric, claim.value.point),
                shapes::metric_text(metric, claim.value.lo),
                shapes::metric_text(metric, claim.value.hi)
            ),
            theme.text,
        ),
    ));
    lines.push(kv(
        theme,
        "rank",
        plain(
            format!("{} of {} by {}", claim.rank, cut.ranked.len(), metric),
            theme.text,
        ),
    ));
    if !claim.flags.is_empty() && !compact {
        let flags = claim
            .flags
            .iter()
            .map(ToString::to_string)
            .collect::<Vec<_>>()
            .join(", ");
        lines.push(kv(theme, "flags", plain(flags, theme.warn)));
    }
    if !compact {
        lines.push(Line::from(""));
    }
    lines.extend(lead_lines(model, cut, width, compact));
    lines
}
