use adperf_client::contract::{CampaignRow, Estimated, FigureMetric, HomePayload};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;

use crate::layout::{Arrangement, inner};
use crate::model::{Hit, Model, Panel, Screen, Tile};
use crate::screens::*;
use crate::text::{Glyphs, group};
use crate::widgets::{Tone, paint, panel, row_style};

fn leading(home: &HomePayload) -> Option<(&CampaignRow, &Estimated)> {
    home.campaigns
        .iter()
        .filter_map(|row| figure(&row.figures, FigureMetric::Conversions).map(|f| (row, f)))
        .max_by(|a, b| a.1.value.point.total_cmp(&b.1.value.point))
}

pub fn draw_overview(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.overview.load.answer() else {
        return;
    };
    let home = &envelope.data;
    draw_tiles(model, arr, frame);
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
            missing_lines(model, &home.unavailable, width, height),
        );
    }
}

pub(crate) fn face(model: &Model, home: &HomePayload, tile: Tile) -> Option<Face> {
    let theme = &model.theme;
    let count_style = |n: i64| if n > 0 { theme.warn } else { theme.good };
    Some(match tile {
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
        _ => return None,
    })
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
    let cols = columns(body.width as usize, name, true);
    let scale = scale_of(
        home.campaigns
            .iter()
            .filter_map(|row| figure(&row.figures, FigureMetric::Conversions)),
    );
    if let Some(head) = arr.head {
        let style = if model.hover == Some(Hit::Head) {
            theme.accent
        } else {
            theme.accent_dim
        };
        frame.render_widget(
            Paragraph::new(Span::styled(head_text("campaign", "conv.", &cols), style)),
            head,
        );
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
        let line = estimate_line(
            model,
            &row.subject.name,
            &cols,
            figure(&row.figures, FigureMetric::Conversions),
            figure(&row.figures, FigureMetric::Cpa),
            Look {
                scale,
                grown,
                selected,
            },
        );
        frame.render_widget(Paragraph::new(line), *rect);
    }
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
