use super::*;

fn leap(year: u32) -> bool {
    year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
}

fn month_length(year: u32, month: u32) -> u32 {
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

fn text(bytes: &[u8]) -> &str {
    let Ok(text) = std::str::from_utf8(bytes) else {
        kani::assume(false);
        unreachable!()
    };
    text
}

#[kani::proof]
#[kani::unwind(12)]
fn day_accepts_only_real_calendar_dates() {
    let bytes: [u8; 10] = kani::any();
    if Day::parse(text(&bytes)).is_some() {
        let year = number(&bytes[0..4]);
        let month = number(&bytes[5..7]);
        let day = number(&bytes[8..10]);
        assert!(bytes[4] == b'-' && bytes[7] == b'-');
        assert!(year >= 1);
        assert!((1..=12).contains(&month));
        assert!(day >= 1 && day <= month_length(year, month));
    }
}

#[kani::proof]
#[kani::unwind(14)]
fn day_refuses_every_length_but_ten() {
    let bytes: [u8; 12] = kani::any();
    let length: usize = kani::any();
    kani::assume(length <= 12 && length != 10);
    assert!(Day::parse(text(&bytes[..length])).is_none());
}

#[kani::proof]
#[kani::unwind(12)]
fn an_accepted_day_formats_back_to_its_input() {
    let bytes: [u8; 10] = kani::any();
    if let Some(day) = Day::parse(text(&bytes)) {
        assert_eq!(day.bytes(), bytes);
    }
}

#[kani::proof]
#[kani::unwind(12)]
fn every_real_calendar_date_is_accepted_and_survives_a_round_trip() {
    let year: u16 = kani::any();
    let month: u8 = kani::any();
    let day: u8 = kani::any();
    kani::assume((1..=9999).contains(&year));
    kani::assume((1..=12).contains(&month));
    kani::assume(day >= 1 && u32::from(day) <= month_length(u32::from(year), u32::from(month)));
    let real = Day { year, month, day };
    assert_eq!(Day::parse(text(&real.bytes())), Some(real));
}

fn id_byte(b: u8) -> bool {
    b.is_ascii_digit() || b.is_ascii_lowercase() || b.is_ascii_uppercase() || b == b'-'
}

#[kani::proof]
#[kani::unwind(8)]
fn a_recommendation_id_is_one_to_the_limit_of_letters_digits_and_dashes() {
    let bytes: [u8; 5] = kani::any();
    let length: usize = kani::any();
    let limit: usize = kani::any();
    kani::assume(length <= 5 && limit <= 4);
    let bytes = &bytes[..length];
    let wanted = !bytes.is_empty() && bytes.len() <= limit && bytes.iter().all(|b| id_byte(*b));
    assert_eq!(RecommendationId::accepts_up_to(text(bytes), limit), wanted);
}

#[kani::proof]
fn the_limits_are_the_documented_numbers() {
    assert_eq!(ID_LIMIT, 64);
    assert_eq!(NOTE_LIMIT, 500);
}

#[kani::proof]
#[kani::unwind(8)]
fn a_recommendation_id_is_decided_by_bytes_for_any_short_utf8_text() {
    let bytes: [u8; 5] = kani::any();
    let length: usize = kani::any();
    kani::assume(length <= 5);
    let bytes = &bytes[..length];
    let wanted = !bytes.is_empty() && bytes.iter().all(|b| id_byte(*b));
    assert_eq!(RecommendationId::accepts(text(bytes)), wanted);
}

fn segment_byte(b: u8) -> bool {
    b.is_ascii_digit()
        || b.is_ascii_lowercase()
        || b.is_ascii_uppercase()
        || matches!(b, b'-' | b'_' | b'.' | b':' | b'~')
}

#[kani::proof]
#[kani::unwind(8)]
fn a_segment_is_a_nonempty_run_of_path_safe_bytes_that_is_not_all_dots() {
    let bytes: [u8; 5] = kani::any();
    let length: usize = kani::any();
    kani::assume(length <= 5);
    let bytes = &bytes[..length];
    let wanted = !bytes.is_empty()
        && bytes.iter().all(|b| segment_byte(*b))
        && !bytes.iter().all(|b| *b == b'.');
    assert_eq!(Segment::accepts(text(bytes)), wanted);
}

fn control(c: char) -> bool {
    matches!(u32::from(c), 0..=0x1f | 0x7f..=0x9f)
}

#[kani::proof]
#[kani::unwind(10)]
fn a_note_holds_no_control_character_but_newline() {
    let bytes: [u8; 4] = kani::any();
    let length: usize = kani::any();
    kani::assume(length <= 4);
    let text = text(&bytes[..length]);
    let wanted = !text.chars().any(|c| control(c) && c != '\n');
    assert_eq!(!Note::has_control(text), wanted);
}

fn characters(bytes: &[u8]) -> usize {
    bytes.iter().filter(|b| **b & 0xC0 != 0x80).count()
}

#[kani::proof]
#[kani::unwind(10)]
fn a_note_counts_characters_against_any_limit() {
    let bytes: [u8; 4] = kani::any();
    let length: usize = kani::any();
    let limit: usize = kani::any();
    kani::assume(length <= 4 && limit <= 4);
    let bytes = &bytes[..length];
    assert_eq!(Note::over(text(bytes), limit), characters(bytes) > limit);
}

#[kani::proof]
#[kani::unwind(510)]
fn a_note_is_cut_off_exactly_at_the_character_limit() {
    let bytes = [b'n'; NOTE_LIMIT + 1];
    let count: usize = kani::any();
    kani::assume((NOTE_LIMIT - 1..=NOTE_LIMIT + 1).contains(&count));
    assert_eq!(
        Note::over(text(&bytes[..count]), NOTE_LIMIT),
        count > NOTE_LIMIT
    );
}

#[kani::proof]
#[kani::unwind(1010)]
fn a_note_counts_characters_not_bytes() {
    let bytes: [u8; 2 * (NOTE_LIMIT + 1)] =
        std::array::from_fn(|i| if i % 2 == 0 { 0xC3 } else { 0xA9 });
    let count: usize = kani::any();
    kani::assume((NOTE_LIMIT - 1..=NOTE_LIMIT + 1).contains(&count));
    assert_eq!(
        Note::over(text(&bytes[..2 * count]), NOTE_LIMIT),
        count > NOTE_LIMIT
    );
}
