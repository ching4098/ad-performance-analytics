use adperf_client::contract::{BriefPayload, HomePayload};
use ratatui::layout::{Constraint, Flex, Layout, Position, Rect};

use crate::keymap::{self, Action, Chip};
use crate::model::{Hit, Model, Panel, Screen, ServiceState, Tile};
use crate::text::wrap;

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
}

#[derive(Clone, Debug)]
pub struct Arrangement {
    pub shell: Shell,
    pub brand: Rect,
    pub tabs: Vec<(Screen, Rect)>,
    pub status: Rect,
    pub chips: Vec<(Chip, Rect)>,
    pub body: Body,
    pub banner: Option<Rect>,
    pub tiles: Vec<(Tile, Rect)>,
    pub panels: Vec<(Panel, Rect)>,
    pub head: Option<Rect>,
    pub rows: Vec<(usize, Rect)>,
    pub wide: bool,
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

pub fn tab_label(model: &Model, screen: Screen) -> String {
    let count = match (screen, model.waiting()) {
        (Screen::Brief, Some(waiting)) => format!(" ({waiting})"),
        _ => String::new(),
    };
    format!("{} {}{}", screen.digit(), screen.title(), count)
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

fn header(model: &Model, shell: &Shell) -> (Rect, Vec<(Screen, Rect)>, Rect) {
    let bar = shell.bar;
    let brand = Rect::new(bar.x, bar.y, 8.min(bar.width), 1);
    let mut x = brand.right() + 1;
    let mut tabs = Vec::new();
    for screen in Screen::ALL {
        let width = tab_label(model, screen).chars().count() as u16 + 2;
        tabs.push((screen, Rect::new(x, bar.y, width, 1)));
        x += width + 1;
    }
    let width = status_label(model).chars().count() as u16 + 2;
    let status = Rect::new(bar.right().saturating_sub(width), bar.y, width, 1);
    (brand, tabs, status)
}

fn footer(model: &Model, shell: &Shell, has_rows: bool) -> Vec<(Chip, Rect)> {
    let chips = keymap::chips(model.screen, model.overlay.is_some(), has_rows);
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
    let (brand, tabs, status) = header(model, &shell);
    let mut out = Arrangement {
        shell,
        brand,
        tabs,
        status,
        chips: Vec::new(),
        body: Body::Statement,
        banner: None,
        tiles: Vec::new(),
        panels: Vec::new(),
        head: None,
        rows: Vec::new(),
        wide: shell.content.width >= WIDE,
    };
    fill(model, &mut out);
    let foot = footer(model, &shell, !out.rows.is_empty());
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
        out.tiles = Tile::ALL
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
    let body = inner(table);
    out.head = Some(Rect::new(body.x, body.y, body.width, 1));
    let visible = body.height.saturating_sub(1) as usize;
    let cursor = model
        .overview
        .cursor
        .min(home.campaigns.len().saturating_sub(1));
    let first = first_visible(cursor, visible);
    for (n, index) in (first..home.campaigns.len().min(first + visible)).enumerate() {
        out.rows.push((
            index,
            Rect::new(body.x, body.y + 1 + n as u16, body.width, 1),
        ));
    }
    let room = inner(needs);
    if home.waiting > 0 && room.height >= 3 {
        let chip = Chip {
            key: "b",
            label: "brief",
            action: Action::Go(Screen::Brief),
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
