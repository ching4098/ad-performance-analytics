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

pub fn clip(text: &str, width: usize) -> String {
    text.chars().take(width).collect()
}

pub fn left(text: &str, width: usize) -> String {
    format!("{:<width$}", clip(text, width))
}

pub fn right(text: &str, width: usize) -> String {
    format!("{:>width$}", clip(text, width))
}

pub struct Glyphs {
    pub seen: char,
    pub low: char,
    pub high: char,
    pub span: char,
    pub point: char,
}

impl Glyphs {
    pub fn pick(ascii: bool) -> Glyphs {
        if ascii {
            Glyphs {
                seen: '.',
                low: '[',
                high: ']',
                span: '-',
                point: '*',
            }
        } else {
            Glyphs {
                seen: '▒',
                low: '├',
                high: '┤',
                span: '─',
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

pub fn bar(spread: &Spread, scale_max: f64, width: usize, glyphs: &Glyphs) -> String {
    let width = width.max(4);
    let top = if scale_max > 0.0 { scale_max } else { 1.0 };
    let cell = |value: f64| ((value / top).clamp(0.0, 1.0) * (width - 1) as f64).round() as usize;
    let point = cell(spread.point).clamp(1, width - 2);
    let low = cell(spread.lo).min(point - 1);
    let high = cell(spread.hi).max(point + 1);
    let seen = cell(spread.so_far);
    let mut cells = vec![' '; width];
    for slot in cells.iter_mut().take(seen) {
        *slot = glyphs.seen;
    }
    for slot in cells.iter_mut().take(high + 1).skip(low) {
        *slot = glyphs.span;
    }
    cells[low] = glyphs.low;
    cells[high] = glyphs.high;
    cells[point] = glyphs.point;
    cells.into_iter().collect()
}

pub fn spinner(tick: u32, ascii: bool) -> char {
    let frames: &[char] = if ascii {
        &['|', '/', '-', '\\']
    } else {
        &['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
    };
    frames[(tick as usize / 2) % frames.len()]
}
