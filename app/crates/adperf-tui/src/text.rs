pub fn group(value: f64) -> String {
    let rounded = value.round() as i64;
    let digits = rounded.unsigned_abs().to_string();
    let mut out = String::new();
    for (i, c) in digits.chars().enumerate() {
        if i > 0 && (digits.len() - i).is_multiple_of(3) {
            out.push(',');
        }
        out.push(c);
    }
    if rounded < 0 {
        out.insert(0, '-');
    }
    out
}

pub fn wrap(text: &str, width: usize) -> Vec<String> {
    let width = width.max(1);
    let mut lines = Vec::new();
    let mut line = String::new();
    for word in text.split_whitespace() {
        let needed = if line.is_empty() { 0 } else { 1 } + word.chars().count();
        if !line.is_empty() && line.chars().count() + needed > width {
            lines.push(std::mem::take(&mut line));
        }
        if !line.is_empty() {
            line.push(' ');
        }
        line.push_str(word);
    }
    if !line.is_empty() {
        lines.push(line);
    }
    lines
}

pub fn ascii_cell(symbol: &str) -> &str {
    match symbol.chars().next() {
        _ if symbol.is_ascii() => symbol,
        Some('±') => "~",
        Some('…') => ".",
        Some('–' | '—' | '−' | '·' | '•') => "-",
        Some('‘' | '’') => "'",
        Some('“' | '”') => "\"",
        Some('×') => "x",
        Some('→') => ">",
        Some('←') => "<",
        _ => "?",
    }
}

pub fn clip(text: &str, width: usize) -> String {
    text.chars().take(width).collect()
}

pub fn keep_ends(text: &str, width: usize) -> String {
    let count = text.chars().count();
    if count <= width || width < 8 {
        return clip(text, width);
    }
    let tail = 6;
    let head = width - tail - 3;
    let end: String = text.chars().skip(count - tail).collect();
    format!("{}...{end}", clip(text, head))
}

pub fn left(text: &str, width: usize) -> String {
    format!("{:<width$}", clip(text, width))
}

pub fn right(text: &str, width: usize) -> String {
    format!("{:>width$}", clip(text, width))
}

pub struct Glyphs {
    pub seen: char,
    pub gap: char,
    pub span: char,
    pub point: char,
}

impl Glyphs {
    pub fn pick(ascii: bool) -> Glyphs {
        if ascii {
            Glyphs {
                seen: '#',
                gap: '.',
                span: '=',
                point: '*',
            }
        } else {
            Glyphs {
                seen: '█',
                gap: '─',
                span: '▄',
                point: '●',
            }
        }
    }
}

pub struct Spread {
    pub so_far: f64,
    pub lo: f64,
    pub point: f64,
    pub hi: f64,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Seg {
    Seen,
    Gap,
    Range,
    Point,
    Blank,
}

pub fn track(spread: &Spread, scale_max: f64, width: usize) -> Vec<Seg> {
    let width = width.max(4);
    let top = if scale_max > 0.0 { scale_max } else { 1.0 };
    let cell = |value: f64| ((value / top).clamp(0.0, 1.0) * (width - 1) as f64).round() as usize;
    let point = cell(spread.point).clamp(1, width - 2);
    let low = cell(spread.lo).min(point - 1);
    let high = cell(spread.hi).max(point + 1).min(width - 1);
    let seen = cell(spread.so_far);
    let mut cells = vec![Seg::Blank; width];
    for slot in cells.iter_mut().take(low) {
        *slot = Seg::Gap;
    }
    for slot in cells.iter_mut().take(seen) {
        *slot = Seg::Seen;
    }
    for slot in cells.iter_mut().take(high + 1).skip(low) {
        *slot = Seg::Range;
    }
    cells[point] = Seg::Point;
    cells
}

pub fn reveal(cells: &mut [Seg], progress: f64) {
    let shown = (cells.len() as f64 * progress.clamp(0.0, 1.0)).ceil() as usize;
    for slot in cells.iter_mut().skip(shown) {
        *slot = Seg::Blank;
    }
}

pub fn spinner(tick: u32, ascii: bool) -> char {
    let frames: &[char] = if ascii {
        &['|', '/', '-', '\\']
    } else {
        &['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
    };
    frames[(tick as usize / 2) % frames.len()]
}

pub fn ellipsis(text: &str, width: usize, ascii: bool) -> String {
    if text.chars().count() <= width {
        return text.to_owned();
    }
    let dots = if ascii { "..." } else { "…" };
    format!(
        "{}{dots}",
        clip(text, width.saturating_sub(dots.chars().count()))
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_long_file_name_keeps_its_extension_when_clipped() {
        assert_eq!(keep_ends("short.csv", 24), "short.csv");
        let long = keep_ends("Campaign performance report 2026-03.csv", 24);
        assert_eq!(long.chars().count(), 24);
        assert!(long.ends_with("03.csv") && long.contains("..."), "{long}");
    }

    fn spread() -> Spread {
        Spread {
            so_far: 474.0,
            lo: 585.0,
            point: 637.0,
            hi: 694.0,
        }
    }

    #[test]
    fn the_track_runs_seen_then_gap_then_range_with_the_estimate_inside_it() {
        let cells = track(&spread(), 700.0, 40);
        let first = |seg| cells.iter().position(|c| *c == seg).expect("segment");
        assert_eq!(cells[0], Seg::Seen);
        assert!(first(Seg::Seen) < first(Seg::Gap));
        assert!(first(Seg::Gap) < first(Seg::Range));
        assert!(first(Seg::Range) < first(Seg::Point));
        assert!(cells.iter().rposition(|c| *c == Seg::Range) > Some(first(Seg::Point)));
        assert_eq!(cells.len(), 40);
    }

    #[test]
    fn revealing_part_of_a_track_blanks_the_rest_and_full_progress_keeps_it() {
        let mut half = track(&spread(), 700.0, 40);
        let full = half.clone();
        reveal(&mut half, 0.5);
        assert!(half[20..].iter().all(|c| *c == Seg::Blank));
        assert_eq!(half[..20], full[..20]);
        let mut whole = full.clone();
        reveal(&mut whole, 1.0);
        assert_eq!(whole, full);
        let mut none = full;
        reveal(&mut none, 0.0);
        assert!(none.iter().all(|c| *c == Seg::Blank));
    }
}
