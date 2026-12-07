use std::time::Duration;

use ratatui::style::{Color, Style};

pub const TICK: Duration = Duration::from_millis(50);
pub const PULSE_STEP: Duration = Duration::from_millis(250);
pub const GROW_TICKS: u32 = 6;
pub const SWEEP_TICKS: u32 = 6;
pub const PULSE_TICKS: u32 = 40;

#[derive(Clone, Debug)]
pub struct Motion {
    pub on: bool,
    pub grow: [Option<u32>; crate::model::Screen::COUNT],
    pub sweep: Option<u32>,
}

impl Motion {
    pub fn new(on: bool) -> Motion {
        Motion {
            on,
            grow: [None; crate::model::Screen::COUNT],
            sweep: None,
        }
    }
}

pub fn wanted<'a>(get: impl Fn(&str) -> Option<&'a str>) -> bool {
    let set = |key: &str| get(key).is_some_and(|value| !value.is_empty());
    !(set("NO_COLOR") || get("ADPERF_REDUCED_MOTION") == Some("1"))
}

pub fn ease_out(t: f64) -> f64 {
    let t = t.clamp(0.0, 1.0);
    1.0 - (1.0 - t).powi(3)
}

pub fn progress(tick: u32, start: u32, span: u32) -> f64 {
    f64::from(tick.wrapping_sub(start)) / f64::from(span)
}

pub fn pulse_level(tick: u32) -> f64 {
    let half = PULSE_TICKS / 2;
    let phase = tick % PULSE_TICKS;
    let rise = if phase < half {
        phase
    } else {
        PULSE_TICKS - phase
    };
    let t = f64::from(rise) / f64::from(half);
    t * t * (3.0 - 2.0 * t)
}

fn channels(color: Color) -> Option<(u8, u8, u8)> {
    match color {
        Color::Rgb(r, g, b) => Some((r, g, b)),
        _ => None,
    }
}

pub fn mix(from: Color, to: Color, t: f64) -> Color {
    match (channels(from), channels(to)) {
        (Some(a), Some(b)) => {
            let at =
                |x: u8, y: u8| (f64::from(x) + (f64::from(y) - f64::from(x)) * t).round() as u8;
            Color::Rgb(at(a.0, b.0), at(a.1, b.1), at(a.2, b.2))
        }
        _ => from,
    }
}

pub fn blend(from: Style, to: Style, t: f64) -> Style {
    match (from.fg, to.fg) {
        (Some(a), Some(b)) => from.fg(mix(a, b, t)),
        _ => from,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn easing_starts_at_zero_ends_at_one_and_never_goes_backwards() {
        assert_eq!(ease_out(0.0), 0.0);
        assert_eq!(ease_out(1.0), 1.0);
        assert_eq!(ease_out(3.0), 1.0);
        let steps: Vec<f64> = (0..=10).map(|n| ease_out(f64::from(n) / 10.0)).collect();
        assert!(steps.windows(2).all(|pair| pair[0] <= pair[1]));
    }

    #[test]
    fn the_pulse_rises_to_full_and_falls_back_within_one_period() {
        assert_eq!(pulse_level(0), 0.0);
        assert_eq!(pulse_level(PULSE_TICKS / 2), 1.0);
        assert_eq!(pulse_level(PULSE_TICKS), 0.0);
        assert!(pulse_level(PULSE_TICKS / 4) > 0.0 && pulse_level(PULSE_TICKS / 4) < 1.0);
    }

    #[test]
    fn colours_mix_halfway_and_a_non_rgb_colour_is_left_alone() {
        assert_eq!(
            mix(Color::Rgb(0, 0, 0), Color::Rgb(200, 100, 50), 0.5),
            Color::Rgb(100, 50, 25)
        );
        assert_eq!(mix(Color::Red, Color::Rgb(1, 2, 3), 0.5), Color::Red);
    }

    #[test]
    fn motion_is_off_under_no_color_or_the_reduced_motion_switch() {
        let with = |pairs: &'static [(&str, &str)]| {
            wanted(|key| pairs.iter().find(|(k, _)| *k == key).map(|(_, v)| *v))
        };
        assert!(with(&[]));
        assert!(!with(&[("NO_COLOR", "1")]));
        assert!(!with(&[("ADPERF_REDUCED_MOTION", "1")]));
        assert!(with(&[("NO_COLOR", ""), ("ADPERF_REDUCED_MOTION", "0")]));
    }
}
