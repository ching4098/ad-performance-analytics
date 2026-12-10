from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SECONDS_PER_DAY = 86400


def segment_sql(con: duckdb.DuckDBPyConnection, top: int) -> str:
    values = [
        str(row[0])
        for row in con.execute(
            "SELECT cat6 FROM raw.criteo_attribution GROUP BY 1 ORDER BY count(*) DESC, 1 LIMIT ?",
            [top],
        ).fetchall()
    ]
    listed = ", ".join(f"'{v}'" for v in values)
    return (
        f"CASE WHEN CAST(cat6 AS VARCHAR) IN ({listed}) THEN CAST(cat6 AS VARCHAR) ELSE 'other' END"
    )


def derive(warehouse: Path, out: Path, top: int) -> dict[str, tuple[int, int, int]]:
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(warehouse), read_only=True)
    keys = (
        f'CAST("timestamp" AS BIGINT) // {SECONDS_PER_DAY} AS day, '
        f"CAST(campaign AS VARCHAR) AS campaign_id, {segment_sql(con, top)} AS seg"
    )
    queries = {
        "criteo_delivery": f"""
            SELECT {keys}, count(*) AS impressions, sum(CAST(click AS BIGINT)) AS clicks,
                   sum(CAST(cost AS DOUBLE)) AS cost
            FROM raw.criteo_attribution
            GROUP BY ALL
        """,
        "criteo_conversions": f"""
            SELECT {keys},
                   CAST(conversion_timestamp AS BIGINT) // {SECONDS_PER_DAY} AS conv_day,
                   count(*) AS conversions
            FROM raw.criteo_attribution
            WHERE CAST(attribution AS INTEGER) = 1 AND CAST(conversion_timestamp AS BIGINT) >= 0
            GROUP BY ALL
        """,
    }
    counts = {}
    for name, sql in queries.items():
        target = (out / f"{name}.parquet").as_posix()
        con.execute(f"COPY ({sql} ORDER BY ALL) TO '{target}' (FORMAT parquet)")
        row = con.execute(f"SELECT count(*), min(day), max(day) FROM '{target}'").fetchall()[0]
        counts[name] = (int(row[0]), int(row[1]), int(row[2]))
    con.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build data/derived/criteo_{delivery,conversions}.parquet from raw.criteo_attribution:"
        " daily delivery and attributed conversions per campaign and cat6 segment, conversions also"
        " keyed by the day they arrived. replay_criteo, changes, delay_horizons, ranking_holdout,"
        " segment_defaults and thin_segments read these files."
    )
    parser.add_argument("--warehouse", type=Path, default=ROOT / "data" / "warehouse.duckdb")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "derived")
    parser.add_argument(
        "--segments",
        type=int,
        default=6,
        help="cat6 values kept by impressions; the rest become 'other'",
    )
    args = parser.parse_args()
    for name, (rows, first, last) in derive(args.warehouse, args.out, args.segments).items():
        print(f"{name}: {rows:,} rows, click days {first} to {last}")


if __name__ == "__main__":
    main()
