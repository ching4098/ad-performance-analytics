use ratatui::Frame;
use ratatui::layout::Rect;
use ratatui::style::{Modifier, Style};
use ratatui::symbols::border;
use ratatui::text::{Line, Span};
use ratatui::widgets::{Block, BorderType, Paragraph};

use crate::keymap::Chip;
use crate::model::Model;
use crate::theme::Theme;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Tone {
    Normal,
    Warn,
    Bad,
}

pub fn ascii_border() -> border::Set<'static> {
    border::Set {
        top_left: "+",
        top_right: "+",
        bottom_left: "+",
        bottom_right: "+",
        vertical_left: "|",
        vertical_right: "|",
        horizontal_top: "-",
        horizontal_bottom: "-",
    }
}

pub fn warn_mark(ascii: bool) -> &'static str {
    if ascii { "! " } else { "⚠ " }
}

pub fn panel(model: &Model, title: &str, focused: bool, tone: Tone) -> Block<'static> {
    let theme = &model.theme;
    let (edge, name) = match tone {
        Tone::Warn => (theme.warn, theme.warn),
        Tone::Bad => (theme.bad, theme.bad),
        Tone::Normal if focused => (theme.accent, theme.accent),
        Tone::Normal => (theme.border, theme.accent),
    };
    let mark = if tone == Tone::Normal {
        ""
    } else {
        warn_mark(model.ascii)
    };
    let block = Block::bordered()
        .border_style(edge)
        .title(Line::from(Span::styled(
            format!(" {mark}{title} "),
            name.add_modifier(Modifier::BOLD),
        )));
    if model.ascii {
        block.border_set(ascii_border())
    } else {
        block.border_type(BorderType::Rounded)
    }
}

pub fn chip_spans(theme: &Theme, chip: &Chip, hovered: bool) -> Vec<Span<'static>> {
    let key = if hovered {
        theme.chip_hover
    } else {
        theme.chip
    };
    vec![
        Span::styled(format!(" {} ", chip.key), key.add_modifier(Modifier::BOLD)),
        Span::styled(format!(" {}", chip.label), theme.muted),
    ]
}

pub fn draw_chip(model: &Model, frame: &mut Frame, chip: &Chip, rect: Rect, hovered: bool) {
    frame.render_widget(
        Paragraph::new(Line::from(chip_spans(&model.theme, chip, hovered))),
        rect,
    );
}

pub fn row_style(theme: &Theme, index: usize, selected: bool, hovered: bool) -> Style {
    if selected {
        theme.selection
    } else if hovered {
        theme.hover
    } else if index % 2 == 1 {
        theme.zebra
    } else {
        Style::new()
    }
}

pub fn paint(frame: &mut Frame, rect: Rect, style: Style) {
    frame.buffer_mut().set_style(rect, style);
}
