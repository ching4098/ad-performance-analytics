fn main() {
    if let Err(error) = adperf_tui::edge::run() {
        eprintln!("adperf: {error}");
        std::process::exit(1);
    }
}
