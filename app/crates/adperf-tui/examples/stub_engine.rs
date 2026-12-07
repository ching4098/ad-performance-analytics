use std::env;
use std::io::{self, Read, Write};
use std::process;

fn main() {
    let mut out = io::stdout().lock();
    for arg in env::args_os().skip(1) {
        writeln!(out, "arg:{}", arg.to_string_lossy()).expect("stdout");
    }
    for key in ["STUB_MARK", "NO_COLOR", "ADPERF_VIA_FRONT"] {
        if let Some(value) = env::var_os(key) {
            writeln!(out, "env:{key}={}", value.to_string_lossy()).expect("stdout");
        }
    }
    let mut stdin = String::new();
    io::stdin().read_to_string(&mut stdin).expect("stdin");
    write!(out, "stdin:{stdin}").expect("stdout");
    out.flush().expect("flush");
    eprintln!("stub engine says hello on stderr");
    let code = env::var("STUB_EXIT")
        .ok()
        .and_then(|text| text.parse().ok())
        .unwrap_or(0);
    process::exit(code);
}
