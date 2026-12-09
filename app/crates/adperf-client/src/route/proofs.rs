use super::*;

fn leap(year: u32) -> bool {
    year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
}

fn days_in_month(year: u32, month: u32) -> u32 {
    match month {
        2 if leap(year) => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    }
}

fn number(bytes: &[u8]) -> u32 {
    bytes
        .iter()
        .fold(0, |total, b| total * 10 + u32::from(b - b'0'))
}

#[kani::proof]
#[kani::unwind(12)]
fn day_accepts_only_real_calendar_dates() {
    let bytes: [u8; 10] = kani::any();
    let Ok(text) = String::from_utf8(bytes.to_vec()) else {
        return;
    };
    if Day::try_from(text).is_ok() {
        let year = number(&bytes[0..4]);
        let month = number(&bytes[5..7]);
        let day = number(&bytes[8..10]);
        assert!((1..=12).contains(&month));
        assert!(day >= 1 && day <= days_in_month(year, month));
    }
}
