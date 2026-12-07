use ratatui::style::{Color, Modifier, Style};

#[derive(Clone, Debug, PartialEq)]
pub struct Theme {
    pub name: &'static str,
    pub bg: Style,
    pub raised: Style,
    pub text: Style,
    pub muted: Style,
    pub accent: Style,
    pub accent_dim: Style,
    pub border: Style,
    pub pill: Style,
    pub chip: Style,
    pub chip_hover: Style,
    pub zebra: Style,
    pub hover: Style,
    pub selection: Style,
    pub good: Style,
    pub bad: Style,
    pub warn: Style,
    pub bar_seen: Style,
    pub bar_gap: Style,
    pub bar_span: Style,
    pub bar_point: Style,
}

const fn rgb(hex: u32) -> Color {
    Color::Rgb((hex >> 16) as u8, (hex >> 8) as u8, hex as u8)
}

fn fg(hex: u32) -> Style {
    Style::new().fg(rgb(hex))
}

fn bg(hex: u32) -> Style {
    Style::new().bg(rgb(hex))
}

fn bold(style: Style) -> Style {
    style.add_modifier(Modifier::BOLD)
}

impl Theme {
    pub fn teal() -> Theme {
        let ground = 0x0b0f0e;
        let accent = 0x2dd4bf;
        Theme {
            name: "teal",
            bg: bg(ground),
            raised: bg(0x101c1a),
            text: fg(0xe6efe9),
            muted: fg(0x8a9c93),
            accent: fg(accent),
            accent_dim: bold(fg(0x1f9484)),
            border: fg(0x2f4a43),
            pill: bold(fg(ground).bg(rgb(accent))),
            chip: fg(0xe6efe9).bg(rgb(0x2a3b36)),
            chip_hover: bold(fg(ground).bg(rgb(accent))),
            zebra: bg(0x0f1816),
            hover: bg(0x16302b),
            selection: bg(0x1a4a42),
            good: fg(0x5fd78a),
            bad: fg(0xff6b78),
            warn: fg(0xf0b84a),
            bar_seen: fg(0x6b7f77),
            bar_gap: fg(0x25332f),
            bar_span: fg(accent),
            bar_point: bold(fg(0xffffff)),
        }
    }

    pub fn plain() -> Theme {
        Theme {
            name: "plain",
            bg: Style::new(),
            raised: Style::new(),
            text: Style::new(),
            muted: Style::new().add_modifier(Modifier::DIM),
            accent: Style::new().add_modifier(Modifier::BOLD),
            accent_dim: Style::new().add_modifier(Modifier::DIM),
            border: Style::new(),
            pill: Style::new().add_modifier(Modifier::REVERSED | Modifier::BOLD),
            chip: Style::new().add_modifier(Modifier::REVERSED),
            chip_hover: Style::new().add_modifier(Modifier::REVERSED | Modifier::BOLD),
            zebra: Style::new(),
            hover: Style::new().add_modifier(Modifier::UNDERLINED),
            selection: Style::new().add_modifier(Modifier::REVERSED),
            good: Style::new(),
            bad: Style::new().add_modifier(Modifier::BOLD),
            warn: Style::new().add_modifier(Modifier::BOLD),
            bar_seen: Style::new().add_modifier(Modifier::DIM),
            bar_gap: Style::new().add_modifier(Modifier::DIM),
            bar_span: Style::new(),
            bar_point: Style::new().add_modifier(Modifier::BOLD),
        }
    }

    pub fn pick<'a>(get: impl Fn(&str) -> Option<&'a str>) -> Theme {
        if get("NO_COLOR").is_some_and(|value| !value.is_empty()) {
            Theme::plain()
        } else {
            Theme::teal()
        }
    }

    pub fn is_plain(&self) -> bool {
        self.name == "plain"
    }
}

impl Default for Theme {
    fn default() -> Self {
        Theme::teal()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn picked(pairs: &'static [(&str, &str)]) -> Theme {
        Theme::pick(|key| pairs.iter().find(|(k, _)| *k == key).map(|(_, v)| *v))
    }

    #[test]
    fn no_color_selects_the_plain_theme_and_anything_else_the_teal_one() {
        assert!(picked(&[("NO_COLOR", "1")]).is_plain());
        assert!(!picked(&[("NO_COLOR", "")]).is_plain());
        assert_eq!(picked(&[]).name, "teal");
    }

    #[test]
    fn the_plain_theme_sets_no_colour() {
        let plain = Theme::plain();
        for style in [
            plain.bg,
            plain.text,
            plain.muted,
            plain.accent,
            plain.border,
        ] {
            assert!(style.fg.is_none() && style.bg.is_none());
        }
        for style in [
            plain.selection,
            plain.good,
            plain.bad,
            plain.warn,
            plain.raised,
            plain.zebra,
            plain.hover,
            plain.pill,
            plain.chip,
            plain.accent_dim,
        ] {
            assert!(style.fg.is_none() && style.bg.is_none());
        }
    }
}
