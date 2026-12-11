use std::ffi::OsString;
use std::fmt;
use std::io::{self, IsTerminal};
use std::path::{Path, PathBuf};
use std::process::{Command, ExitStatus};

use adperf_client::route::{Day, Segment};

use crate::model::{Landing, Screen};

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Launch {
    pub as_of: Option<Day>,
    pub landing: Option<Landing>,
    pub data_dir: Option<PathBuf>,
}

#[derive(Clone, Debug, PartialEq)]
pub enum Invocation {
    Tui(Launch),
    Plain { as_of: Option<Day> },
    PassThrough(Vec<OsString>),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Surroundings {
    pub terminal: bool,
    pub plain_env: bool,
}

impl Surroundings {
    pub fn of_process() -> Self {
        let set = |key: &str| std::env::var_os(key).is_some_and(|value| !value.is_empty());
        Surroundings {
            terminal: io::stdin().is_terminal() && io::stdout().is_terminal(),
            plain_env: set("NO_COLOR") && std::env::var("TERM").is_ok_and(|term| term == "dumb"),
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Usage {
    NeedsTerminal,
    NotText {
        command: &'static str,
    },
    Unknown {
        command: &'static str,
        option: String,
    },
    MissingValue {
        command: &'static str,
        option: String,
    },
    Repeated {
        command: &'static str,
        option: String,
    },
    Invalid {
        command: &'static str,
        option: String,
        why: String,
    },
}

impl fmt::Display for Usage {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Usage::NeedsTerminal => write!(f, "adperf tui needs a terminal."),
            Usage::NotText { command } => {
                write!(f, "adperf {command}: arguments must be valid text")
            }
            Usage::Unknown { command, option } => {
                write!(f, "adperf {command}: unknown option {option}")
            }
            Usage::MissingValue { command, option } => {
                write!(f, "adperf {command}: {option} needs a value")
            }
            Usage::Repeated { command, option } => {
                write!(f, "adperf {command}: {option} was given twice")
            }
            Usage::Invalid {
                command,
                option,
                why,
            } => {
                write!(f, "adperf {command}: {option}: {why}")
            }
        }
    }
}

pub fn parse(args: Vec<OsString>, around: Surroundings) -> Result<Invocation, Usage> {
    let Some(first) = args.first() else {
        return Ok(bare(around));
    };
    match first.to_str() {
        Some("tui") => tui(&args[1..], around),
        Some("--plain") => plain(&args[1..]),
        _ => Ok(Invocation::PassThrough(args)),
    }
}

fn bare(around: Surroundings) -> Invocation {
    match (around.terminal, around.plain_env) {
        (true, true) => Invocation::Plain { as_of: None },
        (true, false) => Invocation::Tui(Launch::default()),
        (false, _) => Invocation::PassThrough(Vec::new()),
    }
}

fn plain(args: &[OsString]) -> Result<Invocation, Usage> {
    const COMMAND: &str = "--plain";
    let mut found = options(COMMAND, args, &["--as-of"])?;
    let as_of = found
        .take("--as-of")
        .map(|text| {
            Day::try_from(text).map_err(|why| Usage::Invalid {
                command: COMMAND,
                option: "--as-of".to_owned(),
                why,
            })
        })
        .transpose()?;
    Ok(Invocation::Plain { as_of })
}

fn tui(args: &[OsString], around: Surroundings) -> Result<Invocation, Usage> {
    const COMMAND: &str = "tui";
    let mut found = options(COMMAND, args, &["--as-of", "--screen", "--data-dir"])?;
    let invalid = |option: &str, why: String| Usage::Invalid {
        command: COMMAND,
        option: option.to_owned(),
        why,
    };
    let as_of = found
        .take("--as-of")
        .map(|text| Day::try_from(text).map_err(|why| invalid("--as-of", why)))
        .transpose()?;
    let landing = found
        .take("--screen")
        .map(|text| landing(&text).map_err(|why| invalid("--screen", why)))
        .transpose()?;
    let data_dir = found.take("--data-dir").map(PathBuf::from);
    if !around.terminal {
        return Err(Usage::NeedsTerminal);
    }
    Ok(Invocation::Tui(Launch {
        as_of,
        landing,
        data_dir,
    }))
}

fn landing(text: &str) -> Result<Landing, String> {
    if let Some(key) = text.strip_prefix("campaign:") {
        return Segment::try_from(key.to_owned()).map(Landing::Campaign);
    }
    Screen::TABS
        .into_iter()
        .find(|screen| screen.title() == text)
        .map(Landing::Tab)
        .ok_or_else(|| {
            let names = Screen::TABS.map(Screen::title).join(", ");
            format!("{text:?} is not a screen ({names}, or campaign:ID)")
        })
}

struct Found(Vec<(&'static str, String)>);

impl Found {
    fn take(&mut self, name: &str) -> Option<String> {
        let at = self.0.iter().position(|(known, _)| *known == name)?;
        Some(self.0.remove(at).1)
    }
}

fn options(
    command: &'static str,
    args: &[OsString],
    names: &[&'static str],
) -> Result<Found, Usage> {
    let mut found: Vec<(&'static str, String)> = Vec::new();
    let mut rest = args.iter();
    while let Some(arg) = rest.next() {
        let text = arg.to_str().ok_or(Usage::NotText { command })?;
        let (flag, inline) = match text.split_once('=') {
            Some((flag, value)) => (flag, Some(value.to_owned())),
            None => (text, None),
        };
        let name = names
            .iter()
            .find(|name| **name == flag)
            .ok_or_else(|| Usage::Unknown {
                command,
                option: text.to_owned(),
            })?;
        let value = match inline {
            Some(value) => value,
            None => rest
                .next()
                .and_then(|next| next.to_str().map(str::to_owned))
                .ok_or_else(|| Usage::MissingValue {
                    command,
                    option: (*name).to_owned(),
                })?,
        };
        if found.iter().any(|(known, _)| known == name) {
            return Err(Usage::Repeated {
                command,
                option: (*name).to_owned(),
            });
        }
        found.push((name, value));
    }
    Ok(Found(found))
}

pub fn plain_args(as_of: Option<&Day>) -> Vec<OsString> {
    let mut args = vec![OsString::from("run")];
    if let Some(day) = as_of {
        args.push(OsString::from("--as-of"));
        args.push(OsString::from(day.to_string()));
    }
    args
}

pub const VIA_FRONT: &str = "ADPERF_VIA_FRONT";

pub fn run_engine(program: &Path, args: &[OsString], no_colour: bool) -> i32 {
    if std::env::var_os(VIA_FRONT).is_some() {
        eprintln!(
            "adperf: {} started adperf again instead of the engine; point ADPERF_SERVE_CMD at adperf-engine",
            program.display()
        );
        return 2;
    }
    let mut command = Command::new(program);
    command.args(args).env(VIA_FRONT, "1");
    if no_colour {
        command.env("NO_COLOR", "1");
    }
    match command.status() {
        Ok(status) => exit_code(status),
        Err(error) => {
            eprintln!("adperf: cannot run {}: {error}", program.display());
            if error.kind() == io::ErrorKind::NotFound {
                127
            } else {
                126
            }
        }
    }
}

fn exit_code(status: ExitStatus) -> i32 {
    if let Some(code) = status.code() {
        return code;
    }
    #[cfg(unix)]
    {
        use std::os::unix::process::ExitStatusExt;
        if let Some(signal) = status.signal() {
            return 128 + signal;
        }
    }
    1
}

#[cfg(test)]
mod tests {
    use super::*;

    const TERMINAL: Surroundings = Surroundings {
        terminal: true,
        plain_env: false,
    };
    const PIPED: Surroundings = Surroundings {
        terminal: false,
        plain_env: false,
    };

    fn args(list: &[&str]) -> Vec<OsString> {
        list.iter().map(OsString::from).collect()
    }

    fn day(text: &str) -> Day {
        Day::try_from(text.to_owned()).expect("day")
    }

    #[test]
    fn no_arguments_on_a_terminal_open_the_interface() {
        assert_eq!(
            parse(args(&[]), TERMINAL),
            Ok(Invocation::Tui(Launch::default()))
        );
    }

    #[test]
    fn no_arguments_without_a_terminal_ask_the_engine_for_its_help() {
        assert_eq!(
            parse(args(&[]), PIPED),
            Ok(Invocation::PassThrough(Vec::new()))
        );
        let dumb = Surroundings {
            terminal: false,
            plain_env: true,
        };
        assert_eq!(
            parse(args(&[]), dumb),
            Ok(Invocation::PassThrough(Vec::new()))
        );
    }

    #[test]
    fn no_color_with_a_dumb_terminal_prints_the_plain_text() {
        let dumb = Surroundings {
            terminal: true,
            plain_env: true,
        };
        assert_eq!(
            parse(args(&[]), dumb),
            Ok(Invocation::Plain { as_of: None })
        );
    }

    #[test]
    fn tui_takes_a_day_a_screen_and_a_data_folder() {
        let parsed = parse(
            args(&[
                "tui",
                "--as-of",
                "2026-03-02",
                "--screen=campaign:c1",
                "--data-dir",
                "d",
            ]),
            TERMINAL,
        );
        let Ok(Invocation::Tui(launch)) = parsed else {
            panic!("{parsed:?}");
        };
        assert_eq!(launch.as_of, Some(day("2026-03-02")));
        assert_eq!(
            launch.landing,
            Some(Landing::Campaign(
                Segment::try_from("c1".to_owned()).expect("segment")
            ))
        );
        assert_eq!(launch.data_dir, Some(PathBuf::from("d")));
    }

    #[test]
    fn tui_takes_its_day_and_campaign_limits_from_the_contract() {
        let refused = |list: &[&str]| parse(args(list), TERMINAL).is_err();
        let before = format!(
            "{}-12-31",
            adperf_client::route::EARLIEST_DAY[..4]
                .parse::<u16>()
                .expect("year")
                - 1
        );
        assert!(refused(&["tui", "--as-of", &before]));
        assert!(!refused(&[
            "tui",
            "--as-of",
            adperf_client::route::EARLIEST_DAY
        ]));
        assert!(refused(&["tui", "--as-of", "2026-02-31"]));
        let longest = format!(
            "campaign:{}",
            "c".repeat(adperf_client::route::SEGMENT_LIMIT)
        );
        let over = format!(
            "campaign:{}",
            "c".repeat(adperf_client::route::SEGMENT_LIMIT + 1)
        );
        assert!(!refused(&["tui", "--screen", &longest]));
        assert!(refused(&["tui", "--screen", &over]));
    }

    #[test]
    fn tui_screens_are_the_tab_names() {
        for screen in Screen::TABS {
            let parsed = parse(args(&["tui", "--screen", screen.title()]), TERMINAL);
            let Ok(Invocation::Tui(launch)) = parsed else {
                panic!("{parsed:?}");
            };
            assert_eq!(launch.landing, Some(Landing::Tab(screen)));
        }
    }

    #[test]
    fn tui_refuses_what_it_cannot_honour_instead_of_dropping_it() {
        let usage = |list: &[&str]| parse(args(list), TERMINAL).unwrap_err().to_string();
        assert_eq!(
            usage(&["tui", "--bogus"]),
            "adperf tui: unknown option --bogus"
        );
        assert_eq!(
            usage(&["tui", "--as-of"]),
            "adperf tui: --as-of needs a value"
        );
        assert_eq!(
            usage(&["tui", "--as-of", "1", "--as-of", "2"]),
            "adperf tui: --as-of was given twice"
        );
        assert!(usage(&["tui", "--as-of", "soon"]).contains("is not a day"));
        assert!(usage(&["tui", "--screen", "nowhere"]).contains("is not a screen"));
        assert!(usage(&["tui", "--screen", "campaign:a/b"]).contains("cannot be used"));
        assert!(usage(&["tui", "run"]).contains("unknown option run"));
    }

    #[test]
    fn tui_without_a_terminal_says_so() {
        assert_eq!(
            parse(args(&["tui"]), PIPED).unwrap_err().to_string(),
            "adperf tui needs a terminal."
        );
    }

    #[test]
    fn plain_runs_the_engine_run_command_for_a_day() {
        assert_eq!(
            parse(args(&["--plain"]), PIPED),
            Ok(Invocation::Plain { as_of: None })
        );
        assert_eq!(
            parse(args(&["--plain", "--as-of", "2026-03-02"]), PIPED),
            Ok(Invocation::Plain {
                as_of: Some(day("2026-03-02"))
            })
        );
        assert_eq!(plain_args(None), args(&["run"]));
        assert_eq!(
            plain_args(Some(&day("2026-03-02"))),
            args(&["run", "--as-of", "2026-03-02"])
        );
        for refused in ["soon", "2026-02-30", "1999-12-31"] {
            assert!(
                parse(args(&["--plain", "--as-of", refused]), PIPED)
                    .unwrap_err()
                    .to_string()
                    .contains("is not a day"),
                "{refused}"
            );
        }
        assert_eq!(
            parse(args(&["--plain", "--json"]), PIPED)
                .unwrap_err()
                .to_string(),
            "adperf --plain: unknown option --json"
        );
    }

    #[test]
    fn everything_else_goes_to_the_engine_unchanged() {
        for list in [
            &["run", "--json"][..],
            &["brief", "--limit", "2"],
            &["ingest", "upload", "f.csv", "--yes"],
            &["--help"],
            &["--version"],
            &["--as-of", "2026-03-02"],
            &["tui2"],
            &["--plain=1"],
            &["--bogus", "tui"],
            &[""],
        ] {
            assert_eq!(
                parse(args(list), TERMINAL),
                Ok(Invocation::PassThrough(args(list))),
                "{list:?}"
            );
        }
    }

    #[test]
    fn arguments_that_are_not_text_still_pass_through() {
        #[cfg(unix)]
        let odd = {
            use std::os::unix::ffi::OsStringExt;
            OsString::from_vec(vec![b'f', 0xff])
        };
        #[cfg(windows)]
        let odd = {
            use std::os::windows::ffi::OsStringExt;
            OsString::from_wide(&[0x66, 0xd800])
        };
        let list = vec![OsString::from("ingest"), odd];
        assert_eq!(
            parse(list.clone(), TERMINAL),
            Ok(Invocation::PassThrough(list))
        );
    }
}
