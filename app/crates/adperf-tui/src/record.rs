use adperf_client::contract::{
    AnalysisRef, HonestyCode, TrackRecordPayload, TrackRecordPayloadByMadeAt,
    TrackRecordPayloadBySize, TrackRecordRow,
};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::text::{Line, Span};
use ratatui::widgets::Paragraph;

use crate::layout::{Arrangement, first_visible, inner};
use crate::model::{Hit, Model, Panel};
use crate::screens::{
    bar_spans, bold, draw_panel, head_row, kv, list_block, marker, plain, text_lines,
};
use crate::text::{Glyphs, Seg, ellipsis, group, left, reveal, right};
use crate::widgets::{Tone, paint, row_style};

const WILSON_Z: f64 = 1.959_963_984_540_054;
const COUNT: usize = 5;
const SHARE: usize = 5;
const LABEL_WIDTH: usize = 16;
const WIDE_KIND: usize = 44;

pub enum Entry<'a> {
    Section(&'static str),
    Row(usize, &'a TrackRecordRow),
    Nothing(&'a str),
}

pub fn rows(payload: &TrackRecordPayload) -> Vec<&TrackRecordRow> {
    let made = match &payload.by_made_at {
        TrackRecordPayloadByMadeAt::Scored(scored) => scored.rows.iter().collect(),
        TrackRecordPayloadByMadeAt::NothingScored(_) => Vec::new(),
    };
    let sized = match &payload.by_size {
        TrackRecordPayloadBySize::Scored(scored) => scored.rows.iter().collect(),
        TrackRecordPayloadBySize::NothingScored(_) => Vec::new(),
    };
    [made, sized].concat()
}

pub fn entries(payload: &TrackRecordPayload) -> Vec<Entry<'_>> {
    let mut out = vec![Entry::Section("by when the forecast was made")];
    let mut index = 0;
    match &payload.by_made_at {
        TrackRecordPayloadByMadeAt::Scored(scored) => {
            for row in &scored.rows {
                out.push(Entry::Row(index, row));
                index += 1;
            }
        }
        TrackRecordPayloadByMadeAt::NothingScored(nothing) => {
            out.push(Entry::Nothing(&nothing.say.text));
        }
    }
    out.push(Entry::Section("by size"));
    match &payload.by_size {
        TrackRecordPayloadBySize::Scored(scored) => {
            for row in &scored.rows {
                out.push(Entry::Row(index, row));
                index += 1;
            }
        }
        TrackRecordPayloadBySize::NothingScored(nothing) => {
            out.push(Entry::Nothing(&nothing.say.text));
        }
    }
    out
}

pub fn window(payload: &TrackRecordPayload, cursor: usize, height: usize) -> Vec<(u16, Entry<'_>)> {
    let all = entries(payload);
    let at = all
        .iter()
        .position(|entry| matches!(entry, Entry::Row(index, _) if *index == cursor))
        .unwrap_or(0);
    let first = if at < height {
        0
    } else {
        first_visible(at, height)
    };
    all.into_iter()
        .skip(first)
        .take(height)
        .enumerate()
        .map(|(n, entry)| (n as u16, entry))
        .collect()
}

pub fn wilson(share: f64, n: i64) -> (f64, f64) {
    if n <= 0 {
        return (0.0, 1.0);
    }
    let n = n as f64;
    let z2 = WILSON_Z * WILSON_Z;
    let centre = (share + z2 / (2.0 * n)) / (1.0 + z2 / n);
    let half =
        WILSON_Z * ((share * (1.0 - share)) / n + z2 / (4.0 * n * n)).sqrt() / (1.0 + z2 / n);
    ((centre - half).max(0.0), (centre + half).min(1.0))
}

fn whole(share: f64) -> i64 {
    (share * 100.0).round() as i64
}

pub fn blurred(rows: &[&TrackRecordRow]) -> bool {
    rows.iter().any(|row| {
        let target = row.in_range.target;
        let share = row.in_range.corrected;
        let (lo, hi) = wilson(share, row.n);
        [share, lo, hi]
            .iter()
            .any(|n| *n != target && whole(*n) == whole(target))
    })
}

pub fn percent(share: f64, one_decimal: bool) -> String {
    if one_decimal {
        format!("{:.1}%", share * 100.0)
    } else {
        format!("{}%", whole(share))
    }
}

fn analysis_name(name: &str) -> String {
    match name {
        "delay_forecast" => "Daily forecast".to_owned(),
        "campaign_total" => "Campaign total".to_owned(),
        "segment_ranking" => "Segment ranking".to_owned(),
        other => other.replace('_', " "),
    }
}

fn horizon_words(params: &str) -> Option<String> {
    let digits = params.split("horizon=").nth(1)?;
    let number: String = digits.chars().take_while(char::is_ascii_digit).collect();
    if number.is_empty() {
        None
    } else if number == "7" {
        Some("early, by day 7".to_owned())
    } else {
        Some(format!("by day {number}"))
    }
}

pub fn kind_of(analysis: &AnalysisRef, stratum: &str, sep: &str, horizon: bool) -> String {
    let age = stratum
        .strip_prefix("age=")
        .and_then(|rest| rest.strip_suffix('d'))
        .filter(|days| !days.is_empty() && days.chars().all(|c| c.is_ascii_digit()));
    let detail = match age {
        Some(days) => format!(
            "made {days} {} in",
            if days == "1" { "day" } else { "days" }
        ),
        None => stratum
            .replace([',', '_'], " ")
            .split_whitespace()
            .collect::<Vec<_>>()
            .join(" "),
    };
    let mut parts = vec![analysis_name(&analysis.name)];
    if let Some(words) = horizon_words(&analysis.params).filter(|_| horizon) {
        parts.push(format!("({words})"));
    }
    parts.push(sep.to_owned());
    parts.push(detail);
    parts.join(" ")
}

pub fn label_word(code: HonestyCode) -> &'static str {
    match code {
        HonestyCode::AboutRight => "About right",
        HonestyCode::TooWide => "Too wide",
        HonestyCode::TooNarrow => "Too narrow",
        HonestyCode::TooFewToJudge => "Too few to judge",
    }
}

fn capital(text: &str) -> String {
    let mut chars = text.chars();
    match chars.next() {
        Some(first) => format!("{}{}", first.to_uppercase(), chars.as_str()),
        None => String::new(),
    }
}

struct Columns {
    kind: usize,
    bar: usize,
}

fn columns(width: usize) -> Columns {
    let fixed = 2 + 1 + COUNT + 2 + 2 + (SHARE + 2) + 1 + LABEL_WIDTH;
    let room = width.saturating_sub(fixed);
    let bar = (room * 2 / 5).clamp(8, 48);
    Columns {
        kind: room.saturating_sub(bar).max(8),
        bar,
    }
}

fn cells(row: &TrackRecordRow, width: usize) -> (Vec<Seg>, usize) {
    let at = |share: f64| (share.clamp(0.0, 1.0) * (width - 1) as f64).round() as usize;
    let share = row.in_range.corrected;
    let (lo, hi) = wilson(share, row.n);
    let mut cells = vec![Seg::Gap; width];
    for slot in cells.iter_mut().take(at(hi) + 1).skip(at(lo)) {
        *slot = Seg::Range;
    }
    cells[at(share)] = Seg::Point;
    (cells, at(row.in_range.target))
}

fn row_line(
    model: &Model,
    row: &TrackRecordRow,
    cols: &Columns,
    pct: bool,
    selected: bool,
) -> Line<'static> {
    let theme = &model.theme;
    let sep = if model.ascii { "-" } else { "·" };
    let (mut cells, aim) = cells(row, cols.bar);
    reveal(&mut cells, model.grow(crate::model::Screen::Record));
    let mut bar = bar_spans(model, &cells);
    if aim < bar.len() && cells[aim] != Seg::Blank {
        bar[aim] = Span::styled(if model.ascii { "|" } else { "┊" }, theme.accent);
    }
    let mark = if selected {
        Span::styled(marker(model.ascii).to_string(), theme.accent)
    } else {
        Span::raw(" ")
    };
    let label_style = if row.label.code == HonestyCode::TooFewToJudge {
        theme.muted
    } else {
        theme.text
    };
    let mut spans = vec![
        mark,
        Span::raw(" "),
        Span::styled(
            left(
                &ellipsis(
                    &kind_of(&row.analysis, &row.stratum, sep, cols.kind >= WIDE_KIND),
                    cols.kind,
                    model.ascii,
                ),
                cols.kind,
            ),
            bold(theme.text),
        ),
        Span::styled(
            format!(" {}  ", right(&group(row.n as f64), COUNT)),
            theme.muted,
        ),
    ];
    spans.extend(bar);
    spans.push(Span::styled(
        format!(
            "  {} ",
            right(&percent(row.in_range.corrected, pct), SHARE + 2)
        ),
        theme.text,
    ));
    spans.push(Span::styled(
        left(label_word(row.label.code), LABEL_WIDTH),
        label_style,
    ));
    Line::from(spans)
}

fn legend(model: &Model) -> Line<'static> {
    let theme = &model.theme;
    let glyphs = Glyphs::pick(model.ascii);
    let aim = if model.ascii { '|' } else { '┊' };
    Line::from(vec![
        Span::raw(" "),
        Span::styled(glyphs.span.to_string().repeat(2), theme.bar_span),
        Span::styled(" 95% interval  ", theme.muted),
        Span::styled(glyphs.point.to_string(), theme.bar_point),
        Span::styled(" share that landed  ", theme.muted),
        Span::styled(aim.to_string(), theme.accent),
        Span::styled(" aim ", theme.muted),
    ])
}

pub fn head_text(width: usize, aim: &str) -> String {
    let cols = columns(width);
    let landed = if aim.is_empty() {
        "landed in range".to_owned()
    } else {
        format!("landed in range (aim {aim})")
    };
    let landed = if landed.chars().count() > cols.bar {
        "landed in range".to_owned()
    } else {
        landed
    };
    format!(
        "  {} {}  {}  {} {}",
        left("kind of forecast", cols.kind),
        right("n", COUNT),
        left(&landed, cols.bar),
        right("share", SHARE + 2),
        left("what it means", LABEL_WIDTH)
    )
}

pub fn aim_words(rows: &[&TrackRecordRow]) -> String {
    let mut targets: Vec<i64> = rows.iter().map(|r| whole(r.in_range.target)).collect();
    targets.sort_unstable();
    targets.dedup();
    targets
        .iter()
        .map(|t| format!("{t}%"))
        .collect::<Vec<_>>()
        .join(" or ")
}

pub fn detail_lines(
    model: &Model,
    row: &TrackRecordRow,
    area: Rect,
    pct: bool,
) -> Vec<Line<'static>> {
    let theme = &model.theme;
    let width = area.width.saturating_sub(2) as usize;
    let sep = if model.ascii { "-" } else { "·" };
    let (lo, hi) = wilson(row.in_range.corrected, row.n);
    let compact = area.height < 9;
    let mut lines = text_lines(&row.label.say.text, width, bold(theme.text));
    if !compact {
        lines.push(Line::from(""));
    }
    lines.extend(text_lines(&row.say.text, width, theme.text));
    if !compact {
        lines.push(Line::from(""));
    }
    lines.push(kv(
        theme,
        "kind",
        plain(
            ellipsis(
                &kind_of(&row.analysis, &row.stratum, sep, true),
                width.saturating_sub(14),
                model.ascii,
            ),
            theme.text,
        ),
    ));
    lines.push(kv(theme, "scored", plain(group(row.n as f64), theme.text)));
    lines.push(kv(
        theme,
        "in range",
        plain(
            format!(
                "{}  95% interval {} to {}",
                percent(row.in_range.corrected, pct),
                percent(lo, pct),
                percent(hi, pct)
            ),
            theme.text,
        ),
    ));
    lines.push(kv(
        theme,
        "aim",
        plain(percent(row.in_range.target, pct), theme.muted),
    ));
    lines
}

pub fn draw_record(model: &Model, arr: &Arrangement, frame: &mut Frame) {
    let Some(envelope) = model.record.load.answer() else {
        return;
    };
    let payload = &envelope.data;
    let theme = &model.theme;
    let all = rows(payload);
    let cursor = model.record.cursor.min(all.len().saturating_sub(1));
    let pct = blurred(&all);
    list_block(
        model,
        frame,
        arr,
        Panel::Kinds,
        "track record",
        format!(" {} kinds scored ", all.len()),
        Some(legend(model)),
    );
    let Some(list) = arr.panel(Panel::Kinds) else {
        return;
    };
    let body = inner(list);
    head_row(
        model,
        frame,
        arr,
        head_text(body.width as usize, &aim_words(&all)),
    );
    let cols = columns(body.width as usize);
    let height = body.height.saturating_sub(1) as usize;
    for (offset, entry) in window(payload, cursor, height) {
        let rect = Rect::new(body.x, body.y + 1 + offset, body.width, 1);
        match entry {
            Entry::Section(title) => {
                frame.render_widget(
                    Paragraph::new(Span::styled(format!(" {title}"), bold(theme.accent))),
                    rect,
                );
            }
            Entry::Nothing(text) => {
                frame.render_widget(
                    Paragraph::new(Span::styled(format!("   {}.", capital(text)), theme.muted)),
                    rect,
                );
            }
            Entry::Row(index, row) => {
                let selected = index == cursor;
                let hovered = model.hover == Some(Hit::Row(index));
                paint(frame, rect, row_style(theme, index, selected, hovered));
                frame.render_widget(
                    Paragraph::new(row_line(model, row, &cols, pct, selected)),
                    rect,
                );
            }
        }
    }
    let area = arr.panel(Panel::Detail).map_or(Rect::default(), inner);
    let lines = all
        .get(cursor)
        .map_or_else(Vec::new, |row| detail_lines(model, row, area, pct));
    draw_panel(
        model,
        frame,
        arr,
        Panel::Detail,
        "this kind",
        Tone::Normal,
        lines,
    );
}
