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

fn ascii(bytes: &[u8]) -> &str {
    kani::assume(bytes.is_ascii());
    std::str::from_utf8(bytes).unwrap_or_default()
}

#[kani::proof]
#[kani::unwind(12)]
fn day_accepts_only_real_calendar_dates() {
    let bytes: [u8; 10] = kani::any();
    if Day::parse(&bytes).is_some() {
        let year = number(&bytes[0..4]);
        let month = number(&bytes[5..7]);
        let day = number(&bytes[8..10]);
        assert!(bytes[4] == b'-' && bytes[7] == b'-');
        assert!(bytes.as_slice() >= EARLIEST_DAY.as_bytes());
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
    assert!(Day::parse(&bytes[..length]).is_none());
}

#[kani::proof]
#[kani::unwind(12)]
fn an_accepted_day_formats_back_to_its_input() {
    let bytes: [u8; 10] = kani::any();
    if let Some(day) = Day::parse(&bytes) {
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
    kani::assume(real.bytes().as_slice() >= EARLIEST_DAY.as_bytes());
    assert_eq!(Day::parse(&real.bytes()), Some(real));
}

#[kani::proof]
#[kani::unwind(12)]
fn a_real_calendar_date_before_the_earliest_day_is_refused() {
    let year: u16 = kani::any();
    let month: u8 = kani::any();
    let day: u8 = kani::any();
    kani::assume((1..=9999).contains(&year));
    kani::assume((1..=12).contains(&month));
    kani::assume(day >= 1 && u32::from(day) <= month_length(u32::from(year), u32::from(month)));
    let early = Day { year, month, day };
    kani::assume(early.bytes().as_slice() < EARLIEST_DAY.as_bytes());
    assert_eq!(Day::parse(&early.bytes()), None);
}

fn id_byte(b: u8) -> bool {
    matches!(b, b'0'..=b'9' | b'a'..=b'z' | b'A'..=b'Z' | b'-')
}

#[kani::proof]
#[kani::unwind(70)]
fn a_recommendation_id_is_one_to_sixty_four_letters_digits_and_dashes() {
    let bytes: [u8; ID_LIMIT + 1] = kani::any();
    let length: usize = kani::any();
    kani::assume(length <= ID_LIMIT + 1);
    let bytes = &bytes[..length];
    let wanted = !bytes.is_empty() && bytes.len() <= 64 && bytes.iter().all(|b| id_byte(*b));
    assert_eq!(RecommendationId::accepts(bytes), wanted);
}

fn segment_byte(b: u8) -> bool {
    matches!(b, b'0'..=b'9' | b'a'..=b'z' | b'A'..=b'Z' | b'-' | b'_' | b'.' | b':' | b'~')
}

#[kani::proof]
#[kani::unwind(18)]
fn a_segment_is_a_nonempty_run_of_path_safe_bytes_that_is_not_all_dots() {
    let bytes: [u8; 16] = kani::any();
    let length: usize = kani::any();
    kani::assume(length <= 16);
    let bytes = &bytes[..length];
    let wanted = !bytes.is_empty()
        && bytes.len() <= SEGMENT_LIMIT
        && bytes.iter().all(|b| segment_byte(*b))
        && !bytes.iter().all(|b| *b == b'.');
    assert_eq!(Segment::accepts(bytes), wanted);
}

#[kani::proof]
#[kani::unwind(131)]
fn a_segment_of_any_length_up_to_one_past_the_limit_is_refused_only_past_it_or_for_a_bad_byte() {
    let length: usize = kani::any();
    kani::assume(length <= SEGMENT_LIMIT + 1);
    let at: usize = kani::any();
    let byte: u8 = kani::any();
    let mut bytes = [b'a'; SEGMENT_LIMIT + 1];
    if at < bytes.len() {
        bytes[at] = byte;
    }
    let wanted = (1..=SEGMENT_LIMIT).contains(&length)
        && (at >= length || segment_byte(byte))
        && !(length == 1 && at == 0 && byte == b'.');
    assert_eq!(Segment::accepts(&bytes[..length]), wanted);
}

fn control(c: char) -> bool {
    matches!(u32::from(c), 0..=0x1f | 0x7f..=0x9f)
}

#[kani::proof]
#[kani::unwind(8)]
fn an_ascii_note_of_up_to_three_bytes_holds_no_control_character_but_newline() {
    let bytes: [u8; 3] = kani::any();
    let length: usize = kani::any();
    kani::assume(length <= 3);
    let text = ascii(&bytes[..length]);
    let wanted = !text.chars().any(|c| control(c) && c != '\n');
    assert_eq!(!Note::has_control(text), wanted);
}

#[kani::proof]
#[kani::unwind(8)]
fn an_ascii_note_of_up_to_four_bytes_counts_characters_against_limits_up_to_four() {
    let bytes: [u8; 4] = kani::any();
    let length: usize = kani::any();
    let limit: usize = kani::any();
    kani::assume(length <= 4 && limit <= 4);
    let text = ascii(&bytes[..length]);
    assert_eq!(Note::over(text, limit), length > limit);
}

#[kani::proof]
fn a_note_counts_a_two_byte_character_once() {
    let text = "\u{e9}\u{e9}";
    assert!(!Note::over(text, 2));
    assert!(Note::over(text, 1));
}

#[kani::proof]
fn the_limits_are_the_documented_numbers() {
    assert_eq!(ID_LIMIT, 64);
    assert_eq!(NOTE_LIMIT, 500);
    assert_eq!(SEGMENT_LIMIT, 128);
    assert_eq!(EARLIEST_DAY, "2000-01-01");
}
