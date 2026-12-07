use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Output, Stdio};

fn stub_engine() -> PathBuf {
    let target = PathBuf::from(env!("CARGO_BIN_EXE_adperf"));
    let target = target.parent().expect("target dir");
    let stub = target
        .join("examples")
        .join(format!("stub_engine{}", std::env::consts::EXE_SUFFIX));
    assert!(stub.is_file(), "{} is not built", stub.display());
    stub
}

fn run(args: &[&str], stdin: &str, env: &[(&str, &str)]) -> Output {
    let mut command = Command::new(env!("CARGO_BIN_EXE_adperf"));
    command
        .args(args)
        .env("ADPERF_SERVE_CMD", stub_engine())
        .envs(env.iter().copied())
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    let mut child = command.spawn().expect("spawn adperf");
    child
        .stdin
        .take()
        .expect("stdin")
        .write_all(stdin.as_bytes())
        .expect("write stdin");
    child.wait_with_output().expect("wait")
}

fn text(bytes: &[u8]) -> String {
    String::from_utf8_lossy(bytes).replace("\r\n", "\n")
}

#[test]
fn script_commands_reach_the_engine_with_their_arguments_unchanged() {
    let out = run(
        &[
            "ingest",
            "upload",
            "a file.csv",
            "--known-at",
            "2026-03-02",
            "--json",
            "--bogus",
        ],
        "",
        &[],
    );
    assert_eq!(out.status.code(), Some(0));
    let seen = text(&out.stdout);
    for expected in [
        "arg:ingest",
        "arg:upload",
        "arg:a file.csv",
        "arg:--known-at",
        "arg:2026-03-02",
        "arg:--json",
        "arg:--bogus",
    ] {
        assert!(seen.contains(expected), "{expected} missing in {seen}");
    }
    assert_eq!(seen.lines().filter(|l| l.starts_with("arg:")).count(), 7);
}

#[test]
fn stdin_stdout_stderr_and_the_environment_pass_through() {
    let out = run(&["run"], "piped in\n", &[("STUB_MARK", "kept")]);
    let seen = text(&out.stdout);
    assert!(seen.contains("stdin:piped in\n"), "{seen}");
    assert!(seen.contains("env:STUB_MARK=kept"), "{seen}");
    assert!(text(&out.stderr).contains("stub engine says hello on stderr"));
}

#[test]
fn the_engine_exit_code_is_the_exit_code() {
    for code in ["0", "1", "3", "42"] {
        let out = run(&["run"], "", &[("STUB_EXIT", code)]);
        assert_eq!(out.status.code(), code.parse::<i32>().ok(), "{code}");
    }
}

#[test]
fn no_arguments_without_a_terminal_ask_the_engine_for_help() {
    let out = run(&[], "", &[]);
    let seen = text(&out.stdout);
    assert_eq!(
        seen.lines().filter(|l| l.starts_with("arg:")).count(),
        0,
        "{seen}"
    );
}

#[test]
fn plain_runs_the_engine_run_command_without_colour() {
    let out = run(&["--plain", "--as-of", "2026-03-02"], "", &[]);
    let seen = text(&out.stdout);
    assert!(
        seen.contains("arg:run\narg:--as-of\narg:2026-03-02\n"),
        "{seen}"
    );
    assert!(seen.contains("env:NO_COLOR=1"), "{seen}");
}

#[test]
fn tui_without_a_terminal_exits_2_and_never_reaches_the_engine() {
    let out = run(&["tui"], "", &[]);
    assert_eq!(out.status.code(), Some(2));
    assert!(text(&out.stderr).contains("adperf tui needs a terminal."));
    assert!(text(&out.stdout).is_empty());
}

#[test]
fn a_missing_engine_exits_127_and_names_it() {
    let out = Command::new(env!("CARGO_BIN_EXE_adperf"))
        .arg("run")
        .env("ADPERF_SERVE_CMD", "no-such-adperf-engine")
        .output()
        .expect("run");
    assert_eq!(out.status.code(), Some(127));
    assert!(text(&out.stderr).contains("no-such-adperf-engine"));
}

#[test]
fn the_engine_learns_it_was_started_by_the_front() {
    let out = run(&["run"], "", &[]);
    assert_eq!(out.status.code(), Some(0));
    assert!(text(&out.stdout).contains("env:ADPERF_VIA_FRONT=1"));
}

#[test]
fn a_front_started_by_the_front_refuses_instead_of_recursing() {
    let out = run(&["run"], "", &[("ADPERF_VIA_FRONT", "1")]);
    assert_eq!(out.status.code(), Some(2));
    assert!(!text(&out.stdout).contains("arg:run"));
    assert!(text(&out.stderr).contains("point ADPERF_SERVE_CMD at adperf-engine"));
}
