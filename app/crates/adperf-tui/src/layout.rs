use std::cmp::Reverse;

use adperf_client::contract::{
    BriefPayload, CampaignPayload, CapabilitiesPayload, ChangesPayload, FigureMetric, HomePayload,
    Reason, SegmentsPayload, TrackRecordPayload,
};
use ratatui::layout::{Constraint, Flex, Layout, Position, Rect};

use crate::data::ROW_HEIGHT;
use crate::keymap::{self, Action, Chip, Live};
use crate::model::{Hit, Model, Panel, Screen, ServiceState, Tile};
use crate::screens::figure;
use crate::shapes::{self, Horizon};
use crate::text::{clip, wrap};

pub const MIN_WIDTH: u16 = 80;
pub const MIN_HEIGHT: u16 = 24;
pub const MAX_WIDTH: u16 = 140;
pub const WIDE: u16 = 110;
pub const TILE_HEIGHT: u16 = 4;
pub const SIDE_WIDTH: u16 = 40;
pub const NEEDS_HEIGHT: u16 = 5;
pub const BRIEF_ROW_HEIGHT: u16 = 2;
const TABLE_CHROME: u16 = 3;
const MIN_TABLE: u16 = 6;
const SELECTED_HEIGHT: u16 = 14;
const MIN_MISSING: u16 = 4;
pub const BANNER_LINES: usize = 2;
const DETAIL_HEIGHT: u16 = 8;
const DATA_DETAIL_HEIGHT: u16 = 6;
const UPLOADS_HEIGHT: u16 = 5;

#[derive(Clone, Copy, Debug)]
pub struct Shell {
    pub bar: Rect,
    pub title: Rect,
    pub content: Rect,
    pub context: Rect,
    pub hints: Rect,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Body {
    Help,
    Statement,
    Overview,
    Brief,
    Changes,
    Record,
    Data,
    Campaign,
    Segments,
}

pub const STRIP_NAME: usize = 14;

#[derive(Clone, Debug)]
pub struct Arrangement {
    pub shell: Shell,
    pub brand: Rect,
    pub tabs: Vec<(Screen, Rect)>,
    pub sections: Vec<(Screen, Rect)>,
    pub horizons: Vec<(usize, Rect)>,
    pub headline: Option<Rect>,
    pub strip: Option<Rect>,
    pub status: Rect,
    pub chips: Vec<(Chip, Rect)>,
    pub body: Body,
    pub banner: Option<Rect>,
    pub tiles: Vec<(Tile, Rect)>,
    pub panels: Vec<(Panel, Rect)>,
    pub head: Option<Rect>,
    pub rows: Vec<(usize, Rect)>,
    pub wide: bool,
    pub collapsed: bool,
    pub modal: Option<Rect>,
}

impl Arrangement {
    pub fn panel(&self, panel: Panel) -> Option<Rect> {
        self.panels
            .iter()
            .find(|(p, _)| *p == panel)
            .map(|(_, rect)| *rect)
    }

    pub fn hit(&self, x: u16, y: u16) -> Option<Hit> {
        let point = Position::new(x, y);
        let inside = |rect: &Rect| rect.contains(point);
        if self.modal.is_some() {
            return self
                .chips
                .iter()
                .find(|(_, rect)| inside(rect))
                .map(|(chip, _)| Hit::Chip(chip.action));
        }
        self.chips
            .iter()
            .find(|(_, rect)| inside(rect))
            .map(|(chip, _)| Hit::Chip(chip.action))
            .or_else(|| {
                self.tabs
                    .iter()
                    .find(|(_, rect)| inside(rect))
                    .map(|(screen, _)| Hit::Tab(*screen))
            })
            .or_else(|| {
                self.sections
                    .iter()
                    .find(|(_, rect)| inside(rect))
                    .map(|(screen, _)| Hit::Section(*screen))
            })
            .or_else(|| {
                self.horizons
                    .iter()
                    .find(|(_, rect)| inside(rect))
                    .map(|(index, _)| Hit::Horizon(*index))
            })
            .or_else(|| {
                self.rows
                    .iter()
                    .find(|(_, rect)| inside(rect))
                    .map(|(index, _)| Hit::Row(*index))
            })
            .or_else(|| self.head.filter(inside).map(|_| Hit::Head))
            .or_else(|| {
                self.tiles
                    .iter()
                    .find(|(_, rect)| inside(rect))
                    .map(|(tile, _)| Hit::Tile(*tile))
            })
            .or_else(|| {
                self.panels
                    .iter()
                    .find(|(_, rect)| inside(rect))
                    .map(|(panel, _)| Hit::Panel(*panel))
            })
    }
}

pub fn too_small(area: Rect) -> bool {
    area.width < MIN_WIDTH || area.height < MIN_HEIGHT
}

pub fn column(area: Rect) -> Rect {
    let width = area.width.min(MAX_WIDTH);
    Rect::new(
        area.x + (area.width - width) / 2,
        area.y,
        width,
        area.height,
    )
}

pub fn shell(area: Rect) -> Shell {
    let breathing = u16::from(area.height > MIN_HEIGHT);
    let [bar, title, _, content, context, hints] = Layout::vertical([
        Constraint::Length(1),
        Constraint::Length(1),
        Constraint::Length(breathing),
        Constraint::Min(1),
        Constraint::Length(1),
        Constraint::Length(1),
    ])
    .areas(column(area));
    Shell {
        bar,
        title,
        content,
        context,
        hints,
    }
}

pub fn inner(rect: Rect) -> Rect {
    Rect::new(
        rect.x.saturating_add(1),
        rect.y.saturating_add(1),
        rect.width.saturating_sub(2),
        rect.height.saturating_sub(2),
    )
}

pub fn tab_screens(model: &Model) -> Vec<Screen> {
    let mut tabs = Screen::TABS.to_vec();
    tabs.extend(model.drill.as_ref().map(|drill| drill.view));
    tabs
}

pub fn tab_label(model: &Model, screen: Screen) -> String {
    let count = match (screen, model.waiting()) {
        (Screen::Brief, Some(waiting)) => format!(" ({waiting})"),
        _ => String::new(),
    };
    match screen.digit() {
        Some(digit) => format!("{digit} {}{count}", screen.title()),
        None => screen.title().to_owned(),
    }
}

pub fn tab_text(model: &Model, screen: Screen, collapsed: bool) -> String {
    match screen.digit() {
        Some(digit) if collapsed && screen != model.screen => {
            let count = match (screen, model.waiting()) {
                (Screen::Brief, Some(waiting)) => format!(" ({waiting})"),
                _ => String::new(),
            };
            format!("{digit}{count}")
        }
        _ => tab_label(model, screen),
    }
}

pub fn strip_name(model: &Model) -> String {
    let name = model.drill.as_ref().map_or("", |drill| drill.name.as_str());
    format!(" {} ", clip(name, STRIP_NAME))
}

pub fn section_label(screen: Screen) -> String {
    format!(
        " {} ",
        if screen == Screen::Campaign {
            "days"
        } else {
            screen.title()
        }
    )
}

pub fn horizon_label(label: &str) -> String {
    format!(" {label} ")
}

fn live(port: u16) -> String {
    if port == 0 {
        "live".to_owned()
    } else {
        format!("live :{port}")
    }
}

pub fn status_label(model: &Model) -> String {
    let (dot, word) = match (&model.service, model.ascii) {
        (ServiceState::Running { port }, false) => ("●", live(*port)),
        (ServiceState::Running { port }, true) => ("*", live(*port)),
        (ServiceState::Starting(_), false) => ("◌", "starting…".to_owned()),
        (ServiceState::Starting(_), true) => ("~", "starting...".to_owned()),
        (ServiceState::Failed(_), false) => ("✕", "not running".to_owned()),
        (ServiceState::Failed(_), true) => ("x", "not running".to_owned()),
    };
    format!("{dot} {word}")
}

pub fn chip_width(chip: &Chip) -> u16 {
    (chip.key.chars().count() + 2 + 1 + chip.label.chars().count()) as u16
}

pub fn banner_lines(model: &Model, width: u16) -> Vec<String> {
    let text = match &model.stale_job() {
        Some(say) => format!("These numbers are from before the latest change. {say}"),
        None => return Vec::new(),
    };
    let mut lines = wrap(&text, (width as usize).saturating_sub(4));
    lines.truncate(BANNER_LINES);
    lines
}

pub fn first_visible(cursor: usize, visible: usize) -> usize {
    (cursor + 1).saturating_sub(visible)
}

fn place_tabs(
    model: &Model,
    bar: Rect,
    start: u16,
    collapsed: bool,
    gap: u16,
) -> (Vec<(Screen, Rect)>, u16) {
    let mut x = start;
    let mut tabs = Vec::new();
    for screen in tab_screens(model) {
        let width = tab_text(model, screen, collapsed).chars().count() as u16 + 2;
        tabs.push((screen, Rect::new(x, bar.y, width, 1)));
        x += width + gap;
    }
    (tabs, x)
}

fn header(model: &Model, shell: &Shell) -> (Rect, Vec<(Screen, Rect)>, Rect, bool) {
    let bar = shell.bar;
    let brand = Rect::new(bar.x, bar.y, 8.min(bar.width), 1);
    let start = brand.right() + 1;
    let width = status_label(model).chars().count() as u16 + 2;
    let status = Rect::new(bar.right().saturating_sub(width), bar.y, width, 1);
    for gap in [1, 0] {
        let (full, end) = place_tabs(model, bar, start, false, gap);
        if end <= status.x {
            return (brand, full, status, false);
        }
    }
    let (short, _) = place_tabs(model, bar, start, true, 1);
    (brand, short, status, true)
}

fn fit_chips(mut chips: Vec<Chip>, width: u16) -> Vec<Chip> {
    let total = |chips: &[Chip]| {
        chips.iter().map(chip_width).sum::<u16>() + 2 * chips.len().saturating_sub(1) as u16
    };
    while total(&chips) > width {
        let Some(at) = chips
            .iter()
            .enumerate()
            .min_by_key(|(index, chip)| (chip.weight, Reverse(*index)))
            .map(|(index, _)| index)
        else {
            break;
        };
        chips.remove(at);
    }
    chips
}

fn footer(model: &Model, shell: &Shell, live: Live) -> Vec<(Chip, Rect)> {
    let wanted = match &model.sheet {
        Some(sheet) => keymap::sheet_chips(sheet.keys()),
        None => keymap::chips(model.screen, model.overlay.is_some(), live),
    };
    let chips = fit_chips(wanted, shell.hints.width);
    let total: u16 =
        chips.iter().map(chip_width).sum::<u16>() + 2 * chips.len().saturating_sub(1) as u16;
    let mut x = shell.hints.x + shell.hints.width.saturating_sub(total) / 2;
    chips
        .into_iter()
        .map(|chip| {
            let rect = Rect::new(x, shell.hints.y, chip_width(&chip), 1);
            x += rect.width + 2;
            (chip, rect)
        })
        .collect()
}

pub fn arrange(model: &Model, area: Rect) -> Option<Arrangement> {
    if too_small(area) {
        return None;
    }
    let shell = shell(area);
    let (brand, tabs, status, collapsed) = header(model, &shell);
    let mut out = Arrangement {
        shell,
        brand,
        tabs,
        sections: Vec::new(),
        horizons: Vec::new(),
        headline: None,
        strip: None,
        status,
        chips: Vec::new(),
        body: Body::Statement,
        banner: None,
        tiles: Vec::new(),
        panels: Vec::new(),
        head: None,
        rows: Vec::new(),
        wide: shell.content.width >= WIDE,
        collapsed,
        modal: model
            .sheet
            .as_ref()
            .map(|sheet| crate::sheet::modal(shell.content, sheet.height())),
    };
    fill(model, &mut out);
    let live = Live {
        rows: !out.rows.is_empty(),
        horizons: out.horizons.len() > 1,
    };
    let foot = footer(model, &shell, live);
    out.chips.splice(0..0, foot);
    Some(out)
}

fn fill(model: &Model, out: &mut Arrangement) {
    let shell = out.shell;
    if model.overlay.is_some() {
        out.body = Body::Help;
        return;
    }
    if !model.is_running() {
        return;
    }
    let mut content = shell.content;
    let banner = banner_lines(model, content.width).len() as u16;
    if banner > 0 {
        out.banner = Some(Rect::new(content.x, content.y, content.width, banner));
        content = Rect::new(
            content.x,
            content.y + banner,
            content.width,
            content.height.saturating_sub(banner),
        );
    }
    match model.screen {
        Screen::Overview => {
            if let Some(home) = model.overview.load.answer() {
                out.body = Body::Overview;
                overview(model, &home.data, content, out);
            }
        }
        Screen::Brief => {
            if let Some(brief) = model.brief.load.answer() {
                out.body = Body::Brief;
                brief_screen(model, &brief.data, content, out);
            }
        }
        Screen::Changes => {
            if let Some(changes) = model.changes.load.answer() {
                out.body = Body::Changes;
                changes_screen(model, &changes.data, content, out);
            }
        }
        Screen::Record => {
            if let Some(record) = model.record.load.answer() {
                out.body = Body::Record;
                record_screen(model, &record.data, content, out);
            }
        }
        Screen::Data => {
            if let Some(data) = model.data.load.answer() {
                out.body = Body::Data;
                data_screen(model, &data.data, content, out);
            }
        }
        Screen::Campaign => {
            if let Some(campaign) = model.campaign.load.answer() {
                out.body = Body::Campaign;
                campaign_screen(model, &campaign.data, content, out);
            }
        }
        Screen::Segments => {
            if let Some(segments) = model.segments.load.answer() {
                out.body = Body::Segments;
                segments_screen(model, &segments.data, content, out);
            }
        }
    }
    if out.body == Body::Statement {
        out.banner = None;
    }
}

fn overview(model: &Model, home: &HomePayload, area: Rect, out: &mut Arrangement) {
    let missing = !home.unavailable.is_empty();
    let hug = (home.campaigns.len() as u16).saturating_add(TABLE_CHROME);
    let (table, selected, needs, miss) = if out.wide {
        let [tiles, main] =
            Layout::vertical([Constraint::Length(TILE_HEIGHT), Constraint::Fill(1)]).areas(area);
        out.tiles = Tile::OVERVIEW
            .into_iter()
            .zip(
                Layout::horizontal([Constraint::Fill(1); 4])
                    .split(tiles)
                    .iter()
                    .copied(),
            )
            .collect();
        let [table, side] =
            Layout::horizontal([Constraint::Fill(1), Constraint::Length(SIDE_WIDTH)]).areas(main);
        let table = Rect::new(table.x, table.y, table.width, hug.min(table.height));
        let reserved = NEEDS_HEIGHT + if missing { MIN_MISSING } else { 0 };
        let selected_stack = if missing {
            Constraint::Length(SELECTED_HEIGHT.min(side.height.saturating_sub(reserved)))
        } else {
            Constraint::Fill(1)
        };
        let mut stack = vec![selected_stack, Constraint::Length(NEEDS_HEIGHT)];
        if missing {
            stack.push(Constraint::Fill(1));
        }
        let parts = Layout::vertical(stack).split(side);
        (table, parts[0], parts[1], parts.get(2).copied())
    } else {
        let room = area.height.saturating_sub(7 + NEEDS_HEIGHT);
        let [table, selected, bottom] = Layout::vertical([
            Constraint::Length(hug.max(MIN_TABLE).min(room.max(MIN_TABLE))),
            Constraint::Length(7),
            Constraint::Length(NEEDS_HEIGHT),
        ])
        .flex(Flex::Start)
        .areas(area);
        let (needs, miss) = if missing {
            let [needs, miss] =
                Layout::horizontal([Constraint::Length(30), Constraint::Fill(1)]).areas(bottom);
            (needs, Some(miss))
        } else {
            (bottom, None)
        };
        (table, selected, needs, miss)
    };
    out.panels.push((Panel::Campaigns, table));
    out.panels.push((Panel::Selected, selected));
    out.panels.push((Panel::NeedsYou, needs));
    if let Some(miss) = miss {
        out.panels.push((Panel::Missing, miss));
    }
    place_rows(out, table, home.campaigns.len(), model.overview.cursor);
    let room = inner(needs);
    if home.waiting > 0 && room.height >= 3 {
        let chip = Chip {
            key: "b",
            label: "brief",
            action: Action::Go(Screen::Brief),
            weight: 7,
        };
        let rect = Rect::new(room.x, room.y + 2, chip_width(&chip).min(room.width), 1);
        out.chips.push((chip, rect));
    }
}

pub fn follow_up_lines(brief: &BriefPayload, width: u16) -> Vec<(usize, bool, String)> {
    brief
        .follow_ups
        .iter()
        .enumerate()
        .flat_map(|(index, follow)| {
            wrap(&follow.say.text, (width as usize).saturating_sub(6))
                .into_iter()
                .enumerate()
                .map(move |(n, line)| (index, n == 0, line))
        })
        .collect()
}

pub fn note_lines(brief: &BriefPayload, width: u16) -> Vec<String> {
    brief
        .notes
        .iter()
        .flat_map(|note| wrap(&note.text, (width as usize).saturating_sub(4)))
        .collect()
}

fn boxed(lines: usize, cap: u16) -> u16 {
    (lines as u16).saturating_add(2).min(cap)
}

fn brief_screen(model: &Model, brief: &BriefPayload, area: Rect, out: &mut Arrangement) {
    let (today, detail, follow, notes) = if out.wide {
        let [left, right] =
            Layout::horizontal([Constraint::Fill(11), Constraint::Fill(9)]).areas(area);
        let follow_height = if brief.follow_ups.is_empty() {
            0
        } else {
            boxed(follow_up_lines(brief, left.width).len(), 9)
        };
        let hug = (brief.items.len() as u16 * BRIEF_ROW_HEIGHT).max(2) + 2;
        let mut left_stack = vec![Constraint::Length(
            hug.min(left.height.saturating_sub(follow_height)),
        )];
        if !brief.follow_ups.is_empty() {
            left_stack.push(Constraint::Length(follow_height));
        }
        let mut right_stack = vec![Constraint::Fill(1)];
        if !brief.notes.is_empty() {
            right_stack.push(Constraint::Length(boxed(
                note_lines(brief, right.width).len(),
                6,
            )));
        }
        let l = Layout::vertical(left_stack).flex(Flex::Start).split(left);
        let r = Layout::vertical(right_stack).split(right);
        (l[0], r[0], l.get(1).copied(), r.get(1).copied())
    } else {
        let want = (brief.items.len() as u16 * BRIEF_ROW_HEIGHT).max(2) + 2;
        let mut stack = vec![Constraint::Length(want), Constraint::Min(7)];
        if !brief.follow_ups.is_empty() {
            stack.push(Constraint::Length(boxed(
                follow_up_lines(brief, area.width).len(),
                5,
            )));
        }
        if !brief.notes.is_empty() {
            stack.push(Constraint::Length(boxed(
                note_lines(brief, area.width).len(),
                4,
            )));
        }
        let parts = Layout::vertical(stack).split(area);
        let mut extra = parts.iter().skip(2).copied();
        let follow = (!brief.follow_ups.is_empty())
            .then(|| extra.next())
            .flatten();
        let notes = (!brief.notes.is_empty()).then(|| extra.next()).flatten();
        (parts[0], parts[1], follow, notes)
    };
    out.panels.push((Panel::Today, today));
    out.panels.push((Panel::Detail, detail));
    if let Some(rect) = follow {
        out.panels.push((Panel::FollowUps, rect));
    }
    if let Some(rect) = notes {
        out.panels.push((Panel::Notes, rect));
    }
    let body = inner(today);
    let visible = (body.height / BRIEF_ROW_HEIGHT) as usize;
    let cursor = model.brief.cursor.min(brief.items.len().saturating_sub(1));
    let first = first_visible(cursor, visible);
    for (n, index) in (first..brief.items.len().min(first + visible)).enumerate() {
        out.rows.push((
            index,
            Rect::new(
                body.x,
                body.y + n as u16 * BRIEF_ROW_HEIGHT,
                body.width,
                BRIEF_ROW_HEIGHT,
            ),
        ));
    }
}

fn place_rows(out: &mut Arrangement, list: Rect, count: usize, cursor: usize) {
    let body = inner(list);
    out.head = Some(Rect::new(body.x, body.y, body.width, 1));
    let visible = body.height.saturating_sub(1) as usize;
    let first = first_visible(cursor.min(count.saturating_sub(1)), visible);
    for (n, index) in (first..count.min(first + visible)).enumerate() {
        out.rows.push((
            index,
            Rect::new(body.x, body.y + 1 + n as u16, body.width, 1),
        ));
    }
}

fn strip(model: &Model, area: Rect, labels: &[String], out: &mut Arrangement) -> Rect {
    let row = Rect::new(area.x, area.y, area.width, 1);
    out.strip = Some(row);
    let mut x = row.x + strip_name(model).chars().count() as u16 + 1;
    for screen in [Screen::Campaign, Screen::Segments] {
        let width = section_label(screen).chars().count() as u16;
        out.sections.push((screen, Rect::new(x, row.y, width, 1)));
        x += width + 1;
    }
    let mut end = row.right();
    let mut placed = Vec::new();
    for (index, label) in labels.iter().enumerate().rev() {
        let width = horizon_label(label).chars().count() as u16;
        if end < x + width + 2 {
            break;
        }
        end -= width;
        placed.push((index, Rect::new(end, row.y, width, 1)));
        end = end.saturating_sub(1);
    }
    placed.reverse();
    out.horizons = placed;
    Rect::new(
        area.x,
        area.y + 1,
        area.width,
        area.height.saturating_sub(1),
    )
}

pub fn summary_lines(changes: &ChangesPayload, width: u16) -> Vec<String> {
    let text = changes
        .summary
        .iter()
        .map(|say| {
            let ends = say.text.ends_with(['.', '!', '?']);
            format!("{}{}", say.text, if ends { "" } else { "." })
        })
        .collect::<Vec<_>>()
        .join(" ");
    wrap(&text, (width as usize).saturating_sub(4))
}

pub fn reason_lines(reasons: &[Reason], width: u16) -> Vec<String> {
    reasons
        .iter()
        .flat_map(|reason| wrap(&reason.say.text, (width as usize).saturating_sub(4)))
        .collect()
}

pub fn headline_lines(campaign: &CampaignPayload, width: u16) -> Vec<String> {
    let Some(number) = figure(&campaign.figures, FigureMetric::Conversions) else {
        return Vec::new();
    };
    let mut lines = wrap(&number.say.text, (width as usize).saturating_sub(2));
    lines.truncate(2);
    lines
}

type Height<'a> = &'a dyn Fn(u16) -> u16;

struct Parts<'a> {
    list: Panel,
    detail: Panel,
    hug: u16,
    summary: Option<Height<'a>>,
    missing: Option<Height<'a>>,
    tiles: Option<[Tile; 4]>,
}

fn arrange_body(out: &mut Arrangement, area: Rect, parts: Parts) -> Rect {
    let mut area = area;
    if out.wide
        && let Some(tiles) = parts.tiles
    {
        let [top, rest] =
            Layout::vertical([Constraint::Length(TILE_HEIGHT), Constraint::Fill(1)]).areas(area);
        out.tiles = tiles
            .into_iter()
            .zip(
                Layout::horizontal([Constraint::Fill(1); 4])
                    .split(top)
                    .iter()
                    .copied(),
            )
            .collect();
        area = rest;
    }
    let (summary, list, detail, missing) = if out.wide {
        let [left, right] =
            Layout::horizontal([Constraint::Fill(11), Constraint::Fill(9)]).areas(area);
        let summary_height = parts
            .summary
            .map_or(0, |height| height(left.width).min(left.height / 2));
        let mut left_stack = Vec::new();
        if parts.summary.is_some() {
            left_stack.push(Constraint::Length(summary_height));
        }
        left_stack.push(Constraint::Length(
            parts.hug.min(left.height.saturating_sub(summary_height)),
        ));
        let mut right_stack = vec![Constraint::Fill(1)];
        if let Some(height) = parts.missing {
            right_stack.push(Constraint::Length(
                height(right.width).min(right.height / 2),
            ));
        }
        let l = Layout::vertical(left_stack).flex(Flex::Start).split(left);
        let r = Layout::vertical(right_stack).split(right);
        let (summary, list) = if parts.summary.is_some() {
            (Some(l[0]), l[1])
        } else {
            (None, l[0])
        };
        (summary, list, r[0], r.get(1).copied())
    } else {
        let summary_height = parts.summary.map_or(0, |height| height(area.width));
        let missing_height = parts.missing.map_or(0, |height| height(area.width));
        let room = area
            .height
            .saturating_sub(summary_height + missing_height + 7);
        let mut stack = Vec::new();
        if parts.summary.is_some() {
            stack.push(Constraint::Length(summary_height));
        }
        stack.push(Constraint::Length(
            parts.hug.max(MIN_TABLE).min(room.max(MIN_TABLE)),
        ));
        stack.push(Constraint::Min(7));
        if parts.missing.is_some() {
            stack.push(Constraint::Length(missing_height));
        }
        let all = Layout::vertical(stack).flex(Flex::Start).split(area);
        let mut next = all.iter().copied();
        let summary = parts.summary.and_then(|_| next.next());
        let list = next.next().unwrap_or_default();
        let detail = next.next().unwrap_or_default();
        (
            summary,
            list,
            detail,
            parts.missing.and_then(|_| next.next()),
        )
    };
    if let Some(rect) = summary {
        out.panels.push((Panel::Summary, rect));
    }
    out.panels.push((parts.list, list));
    out.panels.push((parts.detail, detail));
    if let Some(rect) = missing {
        out.panels.push((Panel::Missing, rect));
    }
    list
}

fn changes_screen(model: &Model, changes: &ChangesPayload, area: Rect, out: &mut Arrangement) {
    let summary = |width: u16| boxed(summary_lines(changes, width).len(), 7);
    let unmet = |width: u16| boxed(reason_lines(&changes.unmet, width).len(), 6);
    let list = arrange_body(
        out,
        area,
        Parts {
            list: Panel::Moves,
            detail: Panel::Detail,
            hug: (changes.campaigns.len() as u16).saturating_add(TABLE_CHROME),
            summary: Some(&summary),
            missing: (!changes.unmet.is_empty()).then_some(&unmet as Height),
            tiles: Tile::of(Screen::Changes),
        },
    );
    place_rows(out, list, changes.campaigns.len(), model.changes.cursor);
}

fn campaign_screen(model: &Model, campaign: &CampaignPayload, area: Rect, out: &mut Arrangement) {
    let labels: Vec<String> = shapes::horizons(campaign)
        .iter()
        .map(Horizon::label)
        .collect();
    let area = strip(model, area, &labels, out);
    let lines = headline_lines(campaign, area.width).len() as u16;
    let area = if lines > 0 {
        out.headline = Some(Rect::new(area.x, area.y, area.width, lines));
        Rect::new(
            area.x,
            area.y + lines,
            area.width,
            area.height.saturating_sub(lines),
        )
    } else {
        area
    };
    let days = shapes::days(campaign, model.horizon()).len();
    let list = arrange_body(
        out,
        area,
        Parts {
            list: Panel::Days,
            detail: Panel::Detail,
            hug: (days as u16).saturating_add(TABLE_CHROME),
            summary: None,
            missing: None,
            tiles: Tile::of(Screen::Campaign),
        },
    );
    place_rows(out, list, days, model.campaign.cursor);
}

fn record_screen(model: &Model, record: &TrackRecordPayload, area: Rect, out: &mut Arrangement) {
    let scored = !crate::record::rows(record).is_empty();
    let wanted = (crate::record::entries(record).len() as u16).saturating_add(TABLE_CHROME);
    let list = if scored {
        let [list, detail] = Layout::vertical([
            Constraint::Length(
                wanted
                    .min(area.height.saturating_sub(DETAIL_HEIGHT))
                    .max(MIN_TABLE),
            ),
            Constraint::Min(DETAIL_HEIGHT.min(area.height / 2)),
        ])
        .flex(Flex::Start)
        .areas(area);
        out.panels.push((Panel::Detail, detail));
        list
    } else {
        Rect::new(area.x, area.y, area.width, wanted.min(area.height))
    };
    out.panels.insert(0, (Panel::Kinds, list));
    let body = inner(list);
    out.head = Some(Rect::new(body.x, body.y, body.width, 1));
    let height = body.height.saturating_sub(1) as usize;
    let cursor = model
        .record
        .cursor
        .min(crate::record::rows(record).len().saturating_sub(1));
    for (offset, entry) in crate::record::window(record, cursor, height) {
        if let crate::record::Entry::Row(index, _) = entry {
            out.rows
                .push((index, Rect::new(body.x, body.y + 1 + offset, body.width, 1)));
        }
    }
}

fn data_screen(model: &Model, data: &CapabilitiesPayload, area: Rect, out: &mut Arrangement) {
    let uploads = UPLOADS_HEIGHT;
    let wanted = (data.capabilities.len() as u16 * ROW_HEIGHT).saturating_add(2);
    let room = area.height.saturating_sub(uploads + DATA_DETAIL_HEIGHT);
    let [list, detail, gap] = Layout::vertical([
        Constraint::Length(wanted.min(room).max(4)),
        Constraint::Min(DATA_DETAIL_HEIGHT),
        Constraint::Length(uploads),
    ])
    .flex(Flex::Start)
    .areas(area);
    out.panels.push((Panel::Asks, list));
    out.panels.push((Panel::Detail, detail));
    out.panels.push((Panel::Uploads, gap));
    let body = inner(list);
    let visible = (body.height / ROW_HEIGHT) as usize;
    let count = data.capabilities.len();
    let cursor = model.data.cursor.min(count.saturating_sub(1));
    let first = first_visible(cursor, visible);
    for (n, index) in (first..count.min(first + visible)).enumerate() {
        out.rows.push((
            index,
            Rect::new(
                body.x,
                body.y + n as u16 * ROW_HEIGHT,
                body.width,
                ROW_HEIGHT,
            ),
        ));
    }
}

fn segments_screen(model: &Model, segments: &SegmentsPayload, area: Rect, out: &mut Arrangement) {
    let area = strip(model, area, &[], out);
    let ranked = shapes::ranking(segments).len();
    let missing = |_: u16| NEEDS_HEIGHT;
    let list = arrange_body(
        out,
        area,
        Parts {
            list: Panel::Ranking,
            detail: Panel::Detail,
            hug: (ranked as u16).saturating_add(TABLE_CHROME),
            summary: None,
            missing: (!segments.unavailable.is_empty()).then_some(&missing as Height),
            tiles: None,
        },
    );
    place_rows(out, list, ranked, model.segments.cursor);
}
