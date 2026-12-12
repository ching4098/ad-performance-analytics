from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
USAGE = """Build the demo ledger from the Conjura multi-region MMM dataset (CC BY 4.0).

Fetches the dataset into <work>/data when it is missing, loads and builds the warehouse, picks
the USD series with the most purchases in the window, replays one daily upload at a time
through engine.ingest_rows, then runs the engine as of the last day. Nothing is written
outside <work>.
"""


def engine_call(*args: str) -> None:
    code = "from adperf.commands import app; app()"
    subprocess.run([sys.executable, "-c", code, *args], check=True)


def ensure_warehouse(data: Path) -> None:
    if not list((data / "raw" / "conjura_mmm").glob("*/conjura_mmm.parquet")):
        engine_call("fetch", "conjura_mmm")
    engine_call("load", "conjura_mmm")
    engine_call("build")


def load_replay():
    path = ROOT / "scripts" / "replay_conjura.py"
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("replay_conjura", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pick(source: Path, days: int, count: int) -> list[str]:
    import duckdb

    con = duckdb.connect(str(source), read_only=True)
    last = con.execute("select max(date) from staging.stg_conjura_mmm_daily").fetchone()[0]
    first = last - timedelta(days=days - 1)
    rows = con.execute(
        """
        select series_id from staging.stg_conjura_mmm_daily
        where date >= ? and currency = 'USD' and territory = 'All Territories'
        group by 1 having count(*) >= ? and sum(all_purchases) > 0
        order by sum(all_purchases) desc limit ?
        """,
        [first, days * 9 // 10, count],
    ).fetchall()
    con.close()
    return sorted(r[0] for r in rows)


def build(days: int, count: int, restate: int) -> str:
    from adperf import engine
    from adperf.config import get_settings
    from adperf.ledger import Mode, open_ledger

    settings = get_settings()
    replay = load_replay()
    series = pick(settings.warehouse_path, days, count)
    total, channel = replay.load_cuts(settings.warehouse_path, series)
    first = max(total["date"]) - timedelta(days=days - 1)
    total, channel = total[total["date"] >= first], channel[channel["date"] >= first]
    last = max(total["date"])
    names = {
        row.campaign_id: row.campaign_name.replace("All Territories / brand ", "Brand ")
        for row in total.drop_duplicates("campaign_id").itertuples()
    }
    total = total.assign(campaign_name=total["campaign_id"].map(names))
    channel = channel.assign(campaign_name=channel["campaign_id"].map(names))
    for stale in (settings.ledger_path, settings.ledger_path.with_suffix(".duckdb.wal")):
        stale.unlink(missing_ok=True)
    con = open_ledger(get_settings(), Mode.read, path=settings.ledger_path).con
    replay.ingest(con, replay.uploads(total, channel, restate, last))
    engine.run(con, as_of=last)
    con.close()
    return f"{len(series)} series, {first} to {last}, ledger at {settings.ledger_path}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=USAGE, formatter_class=argparse.RawTextHelpFormatter
    )
    default = Path(os.environ.get("TEMP", ".")) / "adperf-demo"
    parser.add_argument("--work", type=Path, default=default)
    parser.add_argument("--days", type=int, default=75)
    parser.add_argument("--series", type=int, default=8)
    parser.add_argument("--restate-days", type=int, default=7)
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    data = args.work / "data"
    os.environ["ADPERF_DATA_DIR"] = str(data)
    os.environ["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")
    sys.path.insert(0, str(ROOT / "src"))
    if args.rebuild or not (data / "ledger.duckdb").exists():
        ensure_warehouse(data)
        print(build(args.days, args.series, args.restate_days))
    else:
        print(f"ledger exists at {data / 'ledger.duckdb'}; pass --rebuild to redo it")


if __name__ == "__main__":
    main()
