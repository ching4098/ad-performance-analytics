from __future__ import annotations

import re
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

Rule = tuple[str, str, str, str]

RULES: list[Rule] = [
    (
        r"^http\.(campaign|segments)\.as_of\.(future|far_future)",
        "src/adperf/service/routes.py",
        "if campaign is not None:",
        "Partly. A Day validator cannot know the data window; the existence check must run before the job is submitted in _answer.",
    ),
    (
        r"^http\.changes\.since(_after_as_of|\.far_future|\.future)",
        "src/adperf/service/routes.py",
        "engine.plan_changes(",
        "No. The rule relates since to as_of; it needs a check in the handler or in plan_changes.",
    ),
    (
        r"^http\..*\.(as_of|since)\.",
        "src/adperf/service/routes.py",
        "return date.fromisoformat(raw)",
        "Yes. One strict Day type (YYYY-MM-DD, bounded years) shared by Request.day, the typer date options and route.rs Day.",
    ),
    (
        r"^http\..*\.(show|limit|offset|after)\.",
        "src/adperf/service/routes.py",
        "return default if raw is None else int(raw)",
        "Yes. One WholeNumber parser (ASCII digits, optional bounds) shared by Request.number, typer options and route.rs u32.",
    ),
    (
        r"^cmd\..*\.show\.",
        "src/adperf/commands.py",
        'show: int = typer.Option(10, help="Forecasts to print.")',
        "Yes. Same WholeNumber parser as the service.",
    ),
    (
        r"^cmd\..*\.limit\.",
        "src/adperf/commands.py",
        'limit: int = typer.Option(5, help="Recommendations to show',
        "Yes. Same WholeNumber parser as the service.",
    ),
    (
        r"^cmd\.(brief|run|capabilities|track-record|changes)\.(as_of|since)\.",
        "src/adperf/commands.py",
        'AsOf = typer.Option(None, "--as-of", formats=["%Y-%m-%d"]',
        "Yes. The same strict Day type; strptime accepts 2026-9-5 where the service refuses it.",
    ),
    (
        r"^http\.decision\.field\.(note|id)",
        "src/adperf/service/routes.py",
        "class DecisionRequest(Body):",
        "Yes. Annotated Note and RecommendationId types (500 characters, no control characters; 64 characters of letters, digits and dashes) matching route.rs.",
    ),
    (
        r"^cmd\.(approve|reject|served)\.",
        "src/adperf/commands.py",
        "def _decide(recommendation_id: str",
        "Yes. The same Note and RecommendationId types.",
    ),
    (
        r"^cmd\.explain\.id\.",
        "src/adperf/commands.py",
        "def explain_cmd(estimate_id: str",
        "Yes. The same Segment validator as the route and route.rs.",
    ),
    (
        r"platform\.empty$",
        "src/adperf/service/routes.py",
        'platform=req.one("platform") or AUTO',
        "Yes. One platform parser (empty means auto) shared by the route and the typer option.",
    ),
    (
        r"^http\.preview\.known_at\.|^http\.preview\.json\.known_at|^cmd\.upload\.known_at",
        "src/adperf/engine/_ingest.py",
        "def prepare_upload(",
        "Yes. prepare_upload is the one function both surfaces call; a known_at window check there covers the route and the command.",
    ),
    (
        r"^http\.preview\.(currency|dimension)\.|^cmd\.upload\.(currency|dimension)",
        "src/adperf/engine/_ingest.py",
        "def prepare_upload(",
        "Yes. prepare_upload is the one function both surfaces call; an ISO 4217 check and a dimension-header existence check there cover both.",
    ),
    (
        r"^cmd\.upload\.mapping",
        "src/adperf/mapping.py",
        "return PlatformMapping(**yaml.safe_load(path.read_text(",
        "Yes. load_mapping is the single reader of the mapping file; wrap yaml, OSError and shape errors in MappingError there.",
    ),
    (
        r"^file\..*header_only",
        "src/adperf/mapping.py",
        'out["date"] = parse_dates(frame["date"], mapping.date_formats)',
        "Yes. One MappingError boundary in map_export.",
    ),
    (
        r"^file\..*(ancient|future|year_one)_dates",
        "src/adperf/engine/_ingest.py",
        'rows["date"] = pd.to_datetime(rows["date"]).dt.date',
        "Yes. A day-window issue raised in _normalise.",
    ),
    (
        r"^file\..*currency_words",
        "src/adperf/engine/_ingest.py",
        'currencies = rows["currency"].dropna().unique()',
        "Yes. The same ISO 4217 check as the currency option.",
    ),
    (
        r"^file\..*(spend_inf|spend_1e308|huge_conversions)",
        "src/adperf/mapping.py",
        "return float(text)",
        "Yes. parse_number refuses non-finite values and _normalise flags magnitudes past a bound.",
    ),
    (
        r"^file\..*spend_european",
        "src/adperf/mapping.py",
        '_NUMBER_JUNK.sub("", text)',
        "Yes. Decimal-comma detection in parse_number.",
    ),
    (
        r"^file\..*ddmm_dates",
        "src/adperf/mapping.py",
        '"%m/%d/%Y",',
        "Yes. An ambiguity issue in parse_dates when day-first and month-first both parse.",
    ),
    (
        r"^file\..*(formula_in_name|nul_in_name)",
        "src/adperf/mapping.py",
        "cleaned = frame[col].map(",
        "Yes. Text-cell cleaning in map_export.",
    ),
    (
        r"^file\..*duplicate_header_spend",
        "src/adperf/mapping.py",
        "target_and_preference.setdefault(",
        "Yes. A duplicate-header issue in match_header.",
    ),
    (
        r"^file\..*meta_headers_as_google",
        "src/adperf/mapping.py",
        'raise MappingError(f"no header row matched',
        "Yes. Require a minimum number of matched columns for an explicit platform.",
    ),
    (
        r"^file\..*fractional_counts",
        "src/adperf/engine/_ingest.py",
        'bad = (rows["clicks"] > rows["impressions"])',
        "Yes. A count-shape issue in _normalise.",
    ),
    (
        r"^file\..*latin1_with_utf8_bom",
        "src/adperf/mapping.py",
        "def _decode(raw: bytes)",
        "Yes. _decode is the single decoder.",
    ),
    (
        r"^file\..*cp932_japanese",
        "src/adperf/mapping.py",
        "def detect_platform(raw: bytes)",
        "Yes. Detection and column mapping share the mapping tables.",
    ),
    (
        r"^file\..*name_starts_total",
        "src/adperf/mapping.py",
        "is_total = first_cells.str.startswith(TOTAL_PREFIXES)",
        "Yes. Restrict total-row detection to the date column or to rows without a date.",
    ),
    (
        r"^file\.",
        "src/adperf/mapping.py",
        "def _rows(text: str)",
        "Yes. map_export is the one reader; convert csv.Error and size errors to MappingError there.",
    ),
    (
        r"^config\.init\.(http_timeout|backoff|cache_ttl|retries|rate)",
        "src/adperf/config.py",
        "http_timeout: Positive = 60.0",
        "Yes. Field constraints (finite, ge/gt) on Settings.",
    ),
    (
        r"^config\.init\.(contact|user_agent)",
        "src/adperf/config.py",
        'contact: OneLine = "unset@example.invalid"',
        "Yes. A header-safe string type on Settings.",
    ),
    (
        r"^config\.init\.origins",
        "src/adperf/config.py",
        "service_origins: list[Origin]",
        "Yes. An Origin type on Settings; the env source also needs error mapping.",
    ),
    (
        r"^config\.init\.(ledger|warehouse|service_dir)",
        "src/adperf/config.py",
        "ledger_path: Path | None = None",
        "Yes. A writable-path check when Settings is derived.",
    ),
    (
        r"^config\.",
        "src/adperf/config.py",
        "def get_settings() -> Settings:",
        "Yes. One boundary that turns ValidationError, SettingsError, UnicodeDecodeError and OSError into a one-line message.",
    ),
    (
        r"^ledger\.(command|serve)\.(old_schema|renamed_column|other_database)",
        "src/adperf/engine/_ledger.py",
        "def ensure_schema(",
        "Yes. A schema version check in ensure_schema, used by every opener.",
    ),
    (
        r"^ledger\.serve\.",
        "src/adperf/service/app.py",
        "self.opened = open_ledger(settings, Mode.write)",
        "Yes. open_ledger is the one opener; it maps duckdb.Error to a Refusal there.",
    ),
    (
        r"^ledger\.",
        "src/adperf/ledger.py",
        "con = open_duckdb(target)",
        "Yes. open_ledger is the one opener; it maps duckdb.Error to a Refusal there.",
    ),
    (
        r"^state\.",
        "src/adperf/service/state.py",
        "return ServiceInfo.model_validate_json(path.read_text(",
        "Yes. read_info is the one reader; catch ValueError and bound pid and port in ServiceInfo.",
    ),
    (
        r"^cmd\.other\.analyze_ctr",
        "src/adperf/commands.py",
        "r = run_on_warehouse(con, dataset, limit=limit)",
        "Yes. Typed options plus a warehouse-error boundary in _friendly_errors.",
    ),
    (
        r"^cmd\.other\.analyze_uplift",
        "src/adperf/commands.py",
        "df, features = load_uplift_frame(",
        "Yes. Typed options plus a warehouse-error boundary in _friendly_errors.",
    ),
    (
        r"^cmd\.other\.query",
        "src/adperf/commands.py",
        "rel = con.sql(sql)",
        "Yes. Reject empty SQL and bound max-rows.",
    ),
    (
        r"^http\.size\.streamed",
        "src/adperf/service/server.py",
        "def _read(self, length: int)",
        "No. A transport-level limit in the HTTP handler.",
    ),
    (
        r"^http\.transport\.malformed",
        "src/adperf/service/server.py",
        "class Handler(BaseHTTPRequestHandler)",
        "No. The standard-library parser accepts these headers; a stricter parser or a front check is needed.",
    ),
    (
        r"^http\.preview\.path\.",
        "src/adperf/service/routes.py",
        "if not file.is_file():",
        "No. The route reads any path the caller names; it needs a path policy of its own.",
    ),
    (
        r"^http\.(campaigns|segments|why|jobs)\.id\.",
        "src/adperf/service/routes.py",
        'head, _, tail = path.partition("/")',
        "Yes. One Segment validator in resolve, mirroring route.rs Segment, refusing with 400 before any lookup.",
    ),
    (
        r"^http\.concurrent",
        "src/adperf/service/app.py",
        "PREPARED_KEPT = 4",
        "No. A design limit on kept previews.",
    ),
]


@cache
def line_of(file: str, needle: str) -> str:
    path = ROOT / file
    try:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if needle in line:
                return f"{file}:{number}"
    except OSError:
        pass
    return f"{file}:?"


def locate(case_id: str, family: str) -> tuple[str, str]:
    for pattern, file, needle, shared in RULES:
        if re.search(pattern, case_id):
            return line_of(file, needle), shared
    return "unmapped", "unmapped"
