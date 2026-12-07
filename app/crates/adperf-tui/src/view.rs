use adperf_client::contract::{Reason, ReasonCode};
use adperf_client::startup::{Failure, Step};
use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::style::{Color, Modifier, Style};
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, Paragraph};

use crate::keymap;
use crate::layout::{self, Arrangement, Body, inner};
use crate::model::{Hit, Load, Model, Screen, ServiceState};
use crate::motion::{blend, mix};
use crate::screens;
use crate::text::{ascii_cell, ellipsis, wrap};
use crate::theme::Theme;
use crate::widgets::{Tone, draw_chip, paint, panel};
use crate::{changes, drill};

pub use crate::layout::{MAX_WIDTH, MIN_HEIGHT, MIN_WIDTH};

pub fn hit(model: &Model, x: u16, y: u16) -> Option<Hit> {
    let area = Rect::new(0, 0, model.size.0, model.size.1);
    layout::arrange(model, area)?.hit(x, y)
}

pub fn context(model: &Model) -> String {
    let area = Rect::new(0, 0, model.size.0, model.size.1);
    layout::arrange(model, area).map_or_else(String::new, |arr| describe(model, &arr))
}

fn describe(model: &Model, arr: &Arrangement) -> String {
    if model.overlay.is_some() || !model.is_running() {
        return String::new();
    }
    if let Some(notice) = &model.notice {
        return notice.clone();
    }
    if model.sheet.is_some() && !matches!(model.hover, Some(Hit::Chip(_))) {
        return String::new();
    }
    if arr.rows.is_empty() {
        return match model.hover {
            Some(Hit::Tab(screen) | Hit::Section(screen)) => {
                format!("{}: {}", screen.title(), screen.question())
            }
            Some(Hit::Chip(action)) => keymap::describe(action).unwrap_or_default().to_owned(),
            _ => String::new(),
        };
    }
    let row = |screen: Screen, index: usize| screens::tooltip(model, screen, index);
    match model.hover {
        Some(Hit::Tab(screen) | Hit::Section(screen)) => {
            format!("{}: {}", screen.title(), screen.question())
        }
        Some(Hit::Head) => screens::head_hint(model),
        Some(Hit::Row(index)) => row(model.screen, index).unwrap_or_default(),
        Some(Hit::Chip(action)) => keymap::describe(action).unwrap_or_default().to_owned(),
        Some(Hit::Horizon(_) | Hit::Tile(_) | Hit::Panel(_)) | None => resting(model),
    }
}

fn resting(model: &Model) -> String {
    if let Some(tile) = model.note {
        return tile.explanation().to_owned();
    }
    if let Some(working) = &model.working
        && let Load::Computing(job) = &working.load
    {
        return format!("{} {}", model.spin(), job.say.text);
    }
    if let Some(job) = model.job()
        && model.is_awaiting(model.screen)
    {
        return format!("{} {}", model.spin(), job.say.text);
    }
    match model.screen {
        Screen::Overview => {
            "hover a campaign for its sentence. click a tile to see what it means.".to_owned()
        }
        Screen::Brief => {
            "hover a recommendation for its effect. click one to select it.".to_owned()
        }
        Screen::Changes => {
            "hover a campaign for what changed. click one to select it, click it again to open."
                .to_owned()
        }
        Screen::Record => {
            "hover a kind for how often its forecasts landed in range. click one to select it."
                .to_owned()
        }
        Screen::Data => "hover a question for what it needs. click one to select it.".to_owned(),
        Screen::Campaign => {
            "hover a day for its sentence. click a horizon to switch to it.".to_owned()
        }
        Screen::Segments => "hover a segment for its sentence. click one to select it.".to_owned(),
    }
}

fn sweep_style(style: Style) -> Style {
    match style.bg {
        Some(color) => style.bg(mix(color, Color::White, 0.55)),
        None => style,
    }
}

fn pill_spans(model: &Model, arr: &Arrangement, screen: Screen, rect: Rect) -> Vec<Span<'static>> {
    let theme = &model.theme;
    let label = format!(" {} ", layout::tab_text(model, screen, arr.collapsed));
    let active = screen == model.screen;
    let hovered = model.hover == Some(Hit::Tab(screen));
    let sweep = if active { model.sweep() } else { None };
    let centre = sweep.map(|p| (p * f64::from(rect.width + 4)) as i64 - 2);
    label
        .chars()
        .enumerate()
        .map(|(i, c)| {
            let key = i == 1 && screen.digit().is_some();
            let mut style = if active {
                theme.pill
            } else if hovered {
                theme.text.patch(theme.hover)
            } else if key {
                theme.text
            } else {
                theme.muted
            };
            if key {
                style = style.add_modifier(Modifier::BOLD);
            }
            if centre.is_some_and(|at| (i as i64 - at).abs() <= 1) {
                style = sweep_style(style);
            }
            Span::styled(c.to_string(), style)
        })
        .collect()
}

fn draw_header(model: &Model, frame: &mut Frame, arr: &Arrangement) {
    let theme = &model.theme;
    paint(frame, arr.shell.bar, theme.raised);
    frame.render_widget(
        Paragraph::new(Span::styled(
            " adperf ",
            theme.accent.add_modifier(Modifier::BOLD),
        )),
        arr.brand,
    );
    for (screen, rect) in &arr.tabs {
        frame.render_widget(
            Paragraph::new(Line::from(pill_spans(model, arr, *screen, *rect))),
            *rect,
        );
    }
    let label = layout::status_label(model);
    let (dot, word) = label.split_at(label.char_indices().nth(1).map_or(label.len(), |(i, _)| i));
    let (dot_style, word_style) = match model.service {
        ServiceState::Running { .. } => (
            blend(theme.accent, theme.accent_dim, 1.0 - model.pulse()),
            theme.muted,
        ),
        ServiceState::Starting(_) => (theme.warn, theme.warn),
        ServiceState::Failed(_) => (theme.bad, theme.bad),
    };
    frame.render_widget(
        Paragraph::new(Line::from(vec![
            Span::raw(" "),
            Span::styled(dot.to_owned(), dot_style),
            Span::styled(format!("{word} "), word_style),
        ])),
        arr.status,
    );
    let title = arr.shell.title;
    frame.render_widget(
        Paragraph::new(Span::styled(
            format!(" {}", model.screen.question()),
            theme.muted,
        )),
        title,
    );
    if let Some(day) = model.as_of() {
        frame.render_widget(
            Paragraph::new(Span::styled(format!("as of {day} "), theme.muted)).right_aligned(),
            title,
        );
    }
}

fn draw_footer(model: &Model, frame: &mut Frame, arr: &Arrangement) {
    let theme = &model.theme;
    let text = ellipsis(
        &describe(model, arr),
        (arr.shell.context.width as usize).saturating_sub(4),
        model.ascii,
    );
    frame.render_widget(
        Paragraph::new(Line::from(Span::styled(text, theme.muted)).centered()),
        arr.shell.context,
    );
    for (chip, rect) in &arr.chips {
        let hovered = model.hover == Some(Hit::Chip(chip.action));
        draw_chip(model, frame, chip, *rect, hovered);
    }
}

fn draw_banner(model: &Model, frame: &mut Frame, arr: &Arrangement) {
    let Some(rect) = arr.banner else {
        return;
    };
    let lines: Vec<Line<'static>> = layout::banner_lines(model, rect.width)
        .into_iter()
        .enumerate()
        .map(|(n, text)| {
            let lead = if n == 0 {
                format!(" {} ", model.spin())
            } else {
                "   ".to_owned()
            };
            Line::from(Span::styled(format!("{lead}{text}"), model.theme.warn))
        })
        .collect();
    frame.render_widget(Paragraph::new(lines), rect);
}

fn draw_sweep(model: &Model, frame: &mut Frame, arr: &Arrangement) {
    let Some(progress) = model.sweep() else {
        return;
    };
    let content = arr.shell.content;
    let x = content.x + (progress * f64::from(content.width.saturating_sub(1))) as u16;
    let flash = model.theme.accent.add_modifier(Modifier::BOLD);
    let tops = arr
        .panels
        .iter()
        .map(|(_, rect)| rect)
        .chain(arr.tiles.iter().map(|(_, rect)| rect));
    for rect in tops {
        if x > rect.x && x + 1 < rect.right() {
            frame.buffer_mut()[(x, rect.y)].set_style(flash);
        }
    }
}

pub fn view(model: &Model, frame: &mut Frame) {
    let area = frame.area();
    frame.render_widget(Block::new().style(model.theme.bg), area);
    let Some(arr) = layout::arrange(model, area) else {
        frame.render_widget(
            Paragraph::new(Span::styled(
                "make this window at least 80 by 24.",
                model.theme.text,
            )),
            area,
        );
        return;
    };
    draw_header(model, frame, &arr);
    match arr.body {
        Body::Help => draw_help(model, frame, arr.shell.content),
        Body::Statement => draw_statement(model, frame, arr.shell.content),
        Body::Overview => crate::overview::draw_overview(model, &arr, frame),
        Body::Brief => crate::brief::draw_brief(model, &arr, frame),
        Body::Changes => changes::draw_changes(model, &arr, frame),
        Body::Record => crate::record::draw_record(model, &arr, frame),
        Body::Data => crate::data::draw_data(model, &arr, frame),
        Body::Campaign => drill::draw_campaign(model, &arr, frame),
        Body::Segments => drill::draw_segments(model, &arr, frame),
    }
    draw_banner(model, frame, &arr);
    draw_footer(model, frame, &arr);
    draw_sweep(model, frame, &arr);
    if let Some(rect) = arr.modal {
        frame.render_widget(ratatui::widgets::Clear, arr.shell.content);
        frame.render_widget(Block::new().style(model.theme.bg), arr.shell.content);
        crate::sheet::draw(model, frame, rect);
    }
    if model.ascii {
        keep_ascii(frame);
    }
}

fn keep_ascii(frame: &mut Frame) {
    for cell in &mut frame.buffer_mut().content {
        if !cell.symbol().is_ascii() {
            let plain = ascii_cell(cell.symbol()).to_owned();
            cell.set_symbol(&plain);
        }
    }
}

fn draw_help(model: &Model, frame: &mut Frame, area: Rect) {
    let theme = &model.theme;
    let screen = model.screen;
    let mut lines = vec![Line::from("")];
    for binding in keymap::for_screen(screen) {
        lines.push(Line::from(vec![
            Span::styled(
                format!("  {:<18}", binding.keys),
                theme.text.add_modifier(Modifier::BOLD),
            ),
            Span::styled(binding.does.to_owned(), theme.muted),
        ]));
    }
    lines.push(Line::from(""));
    lines.push(Line::from(Span::styled(
        "  Esc closes this help.",
        theme.muted,
    )));
    let block = panel(
        model,
        &format!("help: {}", screen.title()),
        true,
        Tone::Normal,
    );
    frame.render_widget(block, area);
    frame.render_widget(Paragraph::new(lines), inner(area));
}

struct Statement {
    title: &'static str,
    tone: Tone,
    headline: String,
    headline_style: Style,
    detail: Vec<String>,
    hint: Option<(&'static str, &'static str)>,
}

fn draw_statement(model: &Model, frame: &mut Frame, area: Rect) {
    let theme = &model.theme;
    let block = statement(model, area);
    let mut lines = vec![
        Line::from(Span::styled(
            block.headline.clone(),
            block.headline_style.add_modifier(Modifier::BOLD),
        ))
        .centered(),
    ];
    if !block.detail.is_empty() {
        lines.push(Line::from(""));
    }
    for text in &block.detail {
        lines.push(Line::from(Span::styled(text.clone(), theme.muted)).centered());
    }
    if let Some((key, label)) = block.hint {
        lines.push(Line::from(""));
        lines.push(
            Line::from(vec![
                Span::styled(key.to_owned(), theme.text.add_modifier(Modifier::BOLD)),
                Span::styled(format!(" {label}"), theme.muted),
            ])
            .centered(),
        );
    }
    let body = inner(area);
    let above = (body.height as usize).saturating_sub(lines.len()) / 2;
    let mut padded = vec![Line::from(""); above];
    padded.extend(lines);
    frame.render_widget(panel(model, block.title, false, block.tone), area);
    frame.render_widget(Paragraph::new(padded), body);
}

fn wrapped(text: &str, area: Rect) -> Vec<String> {
    wrap(text, (area.width as usize).saturating_sub(10).min(72))
}

fn statement(model: &Model, area: Rect) -> Statement {
    match &model.service {
        ServiceState::Starting(step) => starting_block(model, *step),
        ServiceState::Failed(failure) => failure_block(model, failure, area),
        ServiceState::Running { .. } => match model.screen {
            Screen::Overview => load_block(model, area, &model.overview.load),
            Screen::Brief => load_block(model, area, &model.brief.load),
            Screen::Changes => load_block(model, area, &model.changes.load),
            Screen::Record => load_block(model, area, &model.record.load),
            Screen::Data => load_block(model, area, &model.data.load),
            Screen::Campaign => load_block(model, area, &model.campaign.load),
            Screen::Segments => load_block(model, area, &model.segments.load),
        },
    }
}

fn starting_block(model: &Model, step: Step) -> Statement {
    let steps = [
        (Step::Looking, "looking for the engine"),
        (Step::Launching, "starting it"),
        (Step::Opening, "opening your data"),
    ];
    let at = steps.iter().position(|(s, _)| *s == step).unwrap_or(0);
    let spin = model.spin().to_string();
    let detail = steps
        .iter()
        .enumerate()
        .map(|(i, (_, text))| {
            let mark = if i < at {
                "done"
            } else if i == at {
                spin.as_str()
            } else {
                " "
            };
            format!("{mark:>4} {text:<24}")
        })
        .collect();
    Statement {
        title: "starting",
        tone: Tone::Normal,
        headline: "starting adperf".to_owned(),
        headline_style: model.theme.text,
        detail,
        hint: Some(("q", "quit")),
    }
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

fn failure_block(model: &Model, failure: &Failure, area: Rect) -> Statement {
    let (title, note) = match failure {
        Failure::DataInUse { pid, .. } => (
            "your data is in use",
            format!(
                "Another adperf holds the data folder{} and is not answering.",
                pid.map_or(String::new(), |p| format!(" (process {p})"))
            ),
        ),
        Failure::ContractMismatch { .. } => (
            "this version of adperf is out of date",
            "The engine speaks a newer contract than this interface was built for.".to_owned(),
        ),
        _ => ("the engine did not start", "Your data is safe.".to_owned()),
    };
    let mut detail = wrapped(&note, area);
    detail.push(String::new());
    detail.extend(wrapped(&failure_details(failure), area));
    let retry = !matches!(failure, Failure::ContractMismatch { .. });
    Statement {
        title: "not running",
        tone: Tone::Bad,
        headline: title.to_owned(),
        headline_style: model.theme.bad,
        detail,
        hint: retry.then_some(("F5", "try again")),
    }
}

fn question(model: &Model, detail: Vec<String>) -> Statement {
    Statement {
        title: model.screen.title(),
        tone: Tone::Normal,
        headline: model.screen.question().to_owned(),
        headline_style: model.theme.text,
        detail,
        hint: Some(("F5", "refresh")),
    }
}

fn load_block<T>(model: &Model, area: Rect, load: &Load<T>) -> Statement {
    let theme: &Theme = &model.theme;
    let spin = model.spin();
    match load {
        Load::Loading => Statement {
            title: "loading",
            tone: Tone::Normal,
            headline: format!("{spin} loading"),
            headline_style: theme.text,
            detail: Vec::new(),
            hint: None,
        },
        Load::Ready(_) | Load::Stale { .. } => question(model, Vec::new()),
        Load::Computing(job) => {
            let mut detail = wrapped(&job.say.text, area);
            detail.push(String::new());
            detail.push(spin.to_string());
            Statement {
                title: "working",
                tone: Tone::Normal,
                headline: "working on it".to_owned(),
                headline_style: theme.text,
                detail,
                hint: Some(("?", "help")),
            }
        }
        Load::Failed { say, .. } => {
            let mut detail = wrapped(&say.text, area);
            detail.extend(wrapped("Upload again, or restart the service.", area));
            Statement {
                title: "failed",
                tone: Tone::Bad,
                headline: "something went wrong".to_owned(),
                headline_style: theme.bad,
                detail,
                hint: Some(("F5", "refresh")),
            }
        }
        Load::Empty(reason) => empty_block(model, area, reason),
        Load::Refused(say) => question(model, wrapped(&say.text, area)),
        Load::Broken(message) => question(model, wrapped(message, area)),
    }
}

fn empty_block(model: &Model, area: Rect, reason: &Reason) -> Statement {
    let headline = if reason.code == ReasonCode::NoUploads {
        "nothing uploaded yet"
    } else {
        model.screen.question()
    };
    let mut detail = wrapped(&reason.say.text, area);
    let hint = if reason.code == ReasonCode::NoUploads {
        ("u", "choose an export")
    } else {
        ("F5", "refresh")
    };
    for step in &reason.next_steps {
        detail.push(String::new());
        detail.push("next step".to_owned());
        let text = if reason.code == ReasonCode::NoUploads {
            step.label.clone()
        } else {
            format!("{}: {}", step.label, step.command)
        };
        detail.extend(wrapped(&text, area));
    }
    Statement {
        title: model.screen.title(),
        tone: Tone::Normal,
        headline: headline.to_owned(),
        headline_style: model.theme.text,
        detail,
        hint: Some(hint),
    }
}
