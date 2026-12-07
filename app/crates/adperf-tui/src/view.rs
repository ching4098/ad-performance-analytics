use adperf_client::contract::{
    BriefPayload, CampaignRow, FigureMetric, HomePayload, Reason, ReasonCode,
};
use adperf_client::startup::{Failure, Step};
use ratatui::Frame;
use ratatui::layout::{Alignment, Constraint, Layout, Rect};
use ratatui::style::{Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, Paragraph};

use crate::keymap;
use crate::model::{Load, Model, Overlay, Screen, ServiceState};
use crate::text::{Glyphs, Spread, bar, clip, group, left, right, spinner, wrap};

pub const MIN_WIDTH: u16 = 80;
pub const MIN_HEIGHT: u16 = 24;
pub const SIDEBAR_FROM: u16 = 120;
const SIDEBAR_WIDTH: u16 = 20;

pub fn view(model: &Model, frame: &mut Frame) {
    let area = frame.area();
    if area.width < MIN_WIDTH || area.height < MIN_HEIGHT {
        let note = Paragraph::new("Make this window at least 80 by 24.").alignment(Alignment::Left);
        frame.render_widget(note, area);
        return;
    }
    let wide = area.width >= SIDEBAR_FROM;
    let (side, main) = if wide {
        let [side, main] =
            Layout::horizontal([Constraint::Length(SIDEBAR_WIDTH), Constraint::Min(1)]).areas(area);
        (Some(side), main)
    } else {
        (None, area)
    };
    let (tabs, content, status, hints) = if wide {
        let [content, status, hints] = Layout::vertical([
            Constraint::Min(1),
            Constraint::Length(1),
            Constraint::Length(1),
        ])
        .areas(main);
        (None, content, status, hints)
    } else {
        let [tabs, content, status, hints] = Layout::vertical([
            Constraint::Length(1),
            Constraint::Min(1),
            Constraint::Length(1),
            Constraint::Length(1),
        ])
        .areas(main);
        (Some(tabs), content, status, hints)
    };
    if let Some(side) = side {
        frame.render_widget(Paragraph::new(sidebar(model)), side);
    }
    if let Some(tabs) = tabs {
        frame.render_widget(Paragraph::new(tab_row(model, tabs.width as usize)), tabs);
    }
    body(model, frame, content, wide);
    frame.render_widget(Paragraph::new(status_line(model)), status);
    let hint = keymap::hints(model.screen);
    frame.render_widget(
        Paragraph::new(Span::styled(hint, Style::new().add_modifier(Modifier::DIM))),
        hints,
    );
}

fn tab_label(model: &Model, screen: Screen) -> String {
    let count = match (screen, model.waiting()) {
        (Screen::Brief, Some(waiting)) => format!(" ({waiting})"),
        _ => String::new(),
    };
    format!("{} {}{}", screen.digit(), screen.title(), count)
}

fn tab_row(model: &Model, width: usize) -> Line<'static> {
    let mut text = String::new();
    for screen in Screen::ALL {
        let label = tab_label(model, screen);
        if screen == model.screen {
            text.push_str(&format!(" [{label}] "));
        } else {
            text.push_str(&format!("  {label}  "));
        }
    }
    let tail = "? help  q quit";
    let pad = width.saturating_sub(text.chars().count() + tail.len());
    text.push_str(&" ".repeat(pad));
    text.push_str(tail);
    Line::from(text)
}

fn sidebar(model: &Model) -> Vec<Line<'static>> {
    let mut lines = vec![Line::from(Span::styled(
        " adperf",
        Style::new().add_modifier(Modifier::BOLD),
    ))];
    for screen in Screen::ALL {
        let label = tab_label(model, screen);
        if screen == model.screen {
            lines.push(Line::from(format!(" [{label}]")));
        } else {
            lines.push(Line::from(format!("  {label}")));
        }
    }
    lines.push(Line::from(""));
    lines.push(Line::from(" ? help  q quit"));
    lines
}

fn status_line(model: &Model) -> Line<'static> {
    let service = match &model.service {
        ServiceState::Starting(_) => "starting".to_owned(),
        ServiceState::Running { port } => format!("service 127.0.0.1:{port}"),
        ServiceState::Failed(_) => "service not running".to_owned(),
    };
    let mut parts = vec![service];
    if let Some(day) = model.as_of() {
        parts.push(format!("as of {day}"));
    }
    if let Some(job) = model.job() {
        parts.push(format!(
            "{} {}",
            spinner(model.tick, model.ascii),
            job.say.text
        ));
    }
    Line::from(format!(" {}", parts.join(" | ")))
}

fn body(model: &Model, frame: &mut Frame, area: Rect, wide: bool) {
    if model.overlay == Some(Overlay::Help) {
        frame.render_widget(Paragraph::new(help_lines(model.screen)), area);
        return;
    }
    match &model.service {
        ServiceState::Starting(step) => {
            frame.render_widget(Paragraph::new(starting_lines(*step)), area);
        }
        ServiceState::Failed(failure) => {
            frame.render_widget(
                Paragraph::new(failure_lines(failure, area.width as usize)),
                area,
            );
        }
        ServiceState::Running { .. } => screen_body(model, frame, area, wide),
    }
}

fn heading(text: &str) -> Line<'static> {
    Line::from(Span::styled(
        text.to_owned(),
        Style::new().add_modifier(Modifier::BOLD),
    ))
}

fn indented(text: &str, indent: usize, width: usize) -> Vec<Line<'static>> {
    wrap(text, width.saturating_sub(indent))
        .into_iter()
        .map(|line| Line::from(format!("{}{}", " ".repeat(indent), line)))
        .collect()
}

fn help_lines(screen: Screen) -> Vec<Line<'static>> {
    let mut lines = vec![
        heading(&format!(" Help: {}", screen.title())),
        Line::from(""),
    ];
    for binding in keymap::for_screen(screen) {
        lines.push(Line::from(format!(
            " {}  {}",
            left(binding.keys, 18),
            binding.does
        )));
    }
    lines.push(Line::from(""));
    lines.push(Line::from(" Esc closes this help."));
    lines
}

fn starting_lines(step: Step) -> Vec<Line<'static>> {
    let steps = [
        (Step::Looking, "Looking for the engine"),
        (Step::Launching, "Starting it"),
        (Step::Opening, "Opening your data"),
    ];
    let at = steps.iter().position(|(s, _)| *s == step).unwrap_or(0);
    let mut lines = vec![heading(" Starting adperf"), Line::from("")];
    for (i, (_, text)) in steps.iter().enumerate() {
        let mark = if i < at {
            "done"
        } else if i == at {
            ">"
        } else {
            " "
        };
        lines.push(Line::from(format!("  {mark:>4} {text}")));
    }
    lines
}

fn failure_details(failure: &Failure) -> String {
    match failure {
        Failure::DataInUse { line, .. } => line.clone(),
        Failure::EngineMissing { command, reason } => format!("{command}: {reason}"),
        Failure::EngineExited { code, line } => {
            let code = code.map_or("no exit code".to_owned(), |c| format!("exit code {c}"));
            format!("{code}: {line}")
        }
        Failure::TimedOut { waited_secs, line } => {
            let tail = if line.is_empty() {
                String::new()
            } else {
                format!(": {line}")
            };
            format!("no answer after {waited_secs} s{tail}")
        }
        Failure::ContractMismatch {
            engine_contract,
            supported_major,
        } => format!(
            "engine contract {engine_contract}, this interface reads major {supported_major}"
        ),
    }
}

fn failure_lines(failure: &Failure, width: usize) -> Vec<Line<'static>> {
    let (title, note) = match failure {
        Failure::DataInUse { pid, .. } => (
            "Your data is in use".to_owned(),
            format!(
                "Another adperf holds the data folder{} and is not answering.",
                pid.map_or(String::new(), |p| format!(" (process {p})"))
            ),
        ),
        Failure::ContractMismatch { .. } => (
            "This version of adperf is out of date".to_owned(),
            "The engine speaks a newer contract than this interface was built for.".to_owned(),
        ),
        _ => (
            "The engine did not start".to_owned(),
            "Your data is safe.".to_owned(),
        ),
    };
    let mut lines = vec![heading(&format!(" {title}")), Line::from("")];
    lines.extend(indented(&note, 1, width));
    lines.push(Line::from(""));
    lines.extend(indented(&failure_details(failure), 3, width));
    if !matches!(failure, Failure::ContractMismatch { .. }) {
        lines.push(Line::from(""));
        lines.push(Line::from(" F5 tries again."));
    }
    lines
}

fn screen_body(model: &Model, frame: &mut Frame, area: Rect, wide: bool) {
    match model.screen {
        Screen::Overview => load_body(model, frame, area, &model.overview.load, |inner| {
            overview_lines(model, &inner.data, area, wide)
        }),
        Screen::Brief => load_body(model, frame, area, &model.brief.load, |inner| {
            brief_lines(model, &inner.data, area)
        }),
    }
}

fn load_body<T>(
    model: &Model,
    frame: &mut Frame,
    area: Rect,
    load: &Load<T>,
    answer: impl Fn(&T) -> Vec<Line<'static>>,
) {
    let width = area.width as usize;
    let spin = spinner(model.tick, model.ascii);
    let question = format!(" {}", model.screen.question());
    let lines: Vec<Line<'static>> = match load {
        Load::Loading => vec![
            heading(&question),
            Line::from(""),
            Line::from(format!(" {spin} Loading")),
        ],
        Load::Ready(inner) => answer(inner),
        Load::Stale { answer: inner, job } => {
            let banner = format!(
                "These numbers are from before the latest change. {}",
                job.say.text
            );
            let wrapped = wrap(&banner, width.saturating_sub(4));
            let height = wrapped.len() as u16 + 2;
            let [top, rest] =
                Layout::vertical([Constraint::Length(height), Constraint::Min(1)]).areas(area);
            let note = Paragraph::new(wrapped.into_iter().map(Line::from).collect::<Vec<_>>())
                .block(Block::bordered());
            frame.render_widget(note, top);
            frame.render_widget(Paragraph::new(answer(inner)), rest);
            return;
        }
        Load::Computing(job) => {
            let mut lines = vec![
                heading(&question),
                Line::from(""),
                heading("   Working on it"),
            ];
            lines.extend(indented(&job.say.text, 3, width));
            lines.push(Line::from(""));
            lines.push(Line::from(format!("   {spin}")));
            lines
        }
        Load::Failed { say, .. } => {
            let mut lines = vec![heading(" Something went wrong"), Line::from("")];
            lines.extend(indented(&say.text, 3, width));
            lines.push(Line::from(""));
            lines.extend(indented("Upload again, or restart the service.", 1, width));
            lines
        }
        Load::Empty(reason) => empty_lines(reason, &question, width),
        Load::Refused(say) => {
            let mut lines = vec![heading(&question), Line::from("")];
            lines.extend(indented(&say.text, 3, width));
            lines
        }
        Load::Broken(message) => {
            let mut lines = vec![heading(&question), Line::from("")];
            lines.extend(indented(message, 3, width));
            lines
        }
    };
    frame.render_widget(Paragraph::new(lines), area);
}

fn empty_lines(reason: &Reason, question: &str, width: usize) -> Vec<Line<'static>> {
    let title = if reason.code == ReasonCode::NoUploads {
        " Nothing uploaded yet".to_owned()
    } else {
        question.to_owned()
    };
    let mut lines = vec![heading(&title), Line::from("")];
    lines.extend(indented(&reason.say.text, 3, width));
    for step in &reason.next_steps {
        lines.push(Line::from(""));
        lines.push(heading(" Next step"));
        lines.extend(indented(
            &format!("{}: {}", step.label, step.command),
            3,
            width,
        ));
    }
    lines
}

struct Columns {
    name: usize,
    bar: usize,
    cost: bool,
}

fn figure(row: &CampaignRow, metric: FigureMetric) -> Option<&adperf_client::contract::Estimated> {
    row.figures
        .iter()
        .find(|f| std::mem::discriminant(&f.metric) == std::mem::discriminant(&metric))
        .map(|f| &f.number)
}

fn overview_lines(model: &Model, home: &HomePayload, area: Rect, wide: bool) -> Vec<Line<'static>> {
    let count = home.campaigns.len();
    let width = area.width as usize;
    let height = area.height as usize;
    let glyphs = Glyphs::pick(model.ascii);
    let bar_width = if wide { 28 } else { 20 };
    let name = home
        .campaigns
        .iter()
        .map(|row| row.subject.name.chars().count())
        .max()
        .unwrap_or(8)
        .clamp(8, 16);
    let mut columns = Columns {
        name,
        bar: bar_width,
        cost: true,
    };
    let used =
        |c: &Columns| 1 + c.name + 1 + 8 + 2 + c.bar + 2 + 7 + if c.cost { 1 + 10 } else { 0 };
    if used(&columns) > width {
        columns.cost = false;
    }
    let scale = home
        .campaigns
        .iter()
        .filter_map(|row| figure(row, FigureMetric::Conversions))
        .map(|f| f.value.hi.max(f.so_far))
        .fold(0.0, f64::max);
    let mut head = format!(
        " {} {}  {}  {}",
        left("Campaign", columns.name),
        right("So far", 8),
        left("Range (80%)", columns.bar),
        right("Conv.", 7)
    );
    if columns.cost {
        head.push_str(&format!(" {}", right("Cost/conv.", 10)));
    }
    let mut footer = vec![Line::from(format!(
        " {} of {} campaigns",
        count, home.total
    ))];
    footer.push(Line::from(format!(" {}", legend(&glyphs))));
    footer.push(Line::from(if home.waiting == 0 {
        " Nothing waits on you.".to_owned()
    } else {
        format!(
            " Waiting on you: {} recommendations. Press b for the Brief.",
            home.waiting
        )
    }));
    if !home.unavailable.is_empty() {
        footer.push(heading(" Missing"));
        for group in &home.unavailable {
            let reasons: Vec<&str> = group.reasons.iter().map(|r| r.say.text.as_str()).collect();
            footer.extend(indented(
                &format!("{}: {}", group.title, reasons.join(" ")),
                2,
                width,
            ));
        }
    }
    footer.truncate(height.saturating_sub(2 + count.min(5)));
    let visible = height.saturating_sub(2 + footer.len()).max(1);
    let cursor = model.overview.cursor.min(count.saturating_sub(1));
    let first = (cursor + 1).saturating_sub(visible);
    let mut lines = vec![
        heading(&format!(" {}", Screen::Overview.question())),
        Line::from(head),
    ];
    for (index, row) in home.campaigns.iter().enumerate().skip(first).take(visible) {
        let conv = figure(row, FigureMetric::Conversions);
        let cpa = figure(row, FigureMetric::Cpa);
        let so_far = conv.map_or("-".to_owned(), |f| group(f.so_far));
        let range = conv.map_or(" ".repeat(columns.bar), |f| {
            bar(
                &Spread {
                    so_far: f.so_far,
                    lo: f.value.lo,
                    point: f.value.point,
                    hi: f.value.hi,
                },
                scale,
                columns.bar,
                &glyphs,
            )
        });
        let point = conv.map_or("-".to_owned(), |f| group(f.value.point));
        let mut text = format!(
            " {} {}  {}  {}",
            left(&row.subject.name, columns.name),
            right(&so_far, 8),
            range,
            right(&point, 7)
        );
        if columns.cost {
            let cost = cpa.map_or("-".to_owned(), |f| format!("{:.2}", f.value.point));
            text.push_str(&format!(" {}", right(&cost, 10)));
        }
        let text = clip(&text, width);
        let style = if index == cursor {
            Style::new().add_modifier(Modifier::REVERSED)
        } else {
            Style::new()
        };
        lines.push(Line::from(Span::styled(text, style)));
    }
    while lines.len() < height.saturating_sub(footer.len()) {
        lines.push(Line::from(""));
    }
    lines.extend(footer);
    lines
}

fn legend(glyphs: &Glyphs) -> String {
    format!(
        "{} seen so far   {}{}{}{}{} 80% range, {} best estimate",
        glyphs.seen, glyphs.low, glyphs.span, glyphs.point, glyphs.span, glyphs.high, glyphs.point
    )
}

fn brief_lines(model: &Model, brief: &BriefPayload, area: Rect) -> Vec<Line<'static>> {
    let width = area.width as usize;
    let height = area.height as usize;
    let mut all: Vec<Line<'static>> = vec![heading(&format!(" {}", Screen::Brief.question()))];
    if !brief.follow_ups.is_empty() {
        all.push(heading(" How earlier advice went"));
        for follow in &brief.follow_ups {
            all.extend(indented(&follow.say.text, 3, width));
        }
    }
    all.push(heading(&format!(
        " Today ({} shown, {} held back)",
        brief.items.len(),
        brief.held_back
    )));
    let cursor = model.brief.cursor.min(brief.items.len().saturating_sub(1));
    let mut span = (0, 0);
    for (index, item) in brief.items.iter().enumerate() {
        let start = all.len();
        let marker = if index == cursor { ">" } else { " " };
        let prefix = format!(" {marker} {:<2} ", index + 1);
        let style = if index == cursor {
            Style::new().add_modifier(Modifier::REVERSED)
        } else {
            Style::new()
        };
        for (n, line) in wrap(&item.say.text, width.saturating_sub(prefix.len()))
            .into_iter()
            .enumerate()
        {
            let lead = if n == 0 {
                prefix.clone()
            } else {
                " ".repeat(prefix.len())
            };
            all.push(Line::from(Span::styled(format!("{lead}{line}"), style)));
        }
        all.extend(indented(&item.effect.say.text, prefix.len(), width));
        all.extend(indented(&item.confidence.say.text, prefix.len(), width));
        if index == cursor {
            span = (start, all.len() - 1);
        }
    }
    for note in &brief.notes {
        all.extend(indented(&note.text, 1, width));
    }
    let offset = (span.1 + 1).saturating_sub(height).min(span.0);
    all.into_iter().skip(offset).take(height).collect()
}
