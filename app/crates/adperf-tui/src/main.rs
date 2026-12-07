use std::env;
use std::ffi::OsString;
use std::path::Path;
use std::process;

use adperf_client::startup;
use adperf_tui::edge;
use adperf_tui::front::{self, Invocation, Surroundings};

fn engine() -> std::path::PathBuf {
    startup::engine_program(
        &adperf_client::state::Vars::from_process(),
        Path::new(env!("CARGO_MANIFEST_DIR")),
    )
}

fn main() {
    let args: Vec<OsString> = env::args_os().skip(1).collect();
    let code = match front::parse(args, Surroundings::of_process()) {
        Err(usage) => {
            eprintln!("{usage}");
            2
        }
        Ok(Invocation::Tui(launch)) => match edge::run(launch) {
            Ok(()) => 0,
            Err(error) => {
                eprintln!("adperf: {error}");
                1
            }
        },
        Ok(Invocation::Plain { as_of }) => {
            front::run_engine(&engine(), &front::plain_args(as_of.as_deref()), true)
        }
        Ok(Invocation::PassThrough(args)) => front::run_engine(&engine(), &args, false),
    };
    process::exit(code);
}
