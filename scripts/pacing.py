from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from adperf.config import get_settings

KINDS = ("brand_spend", "channel_spend", "brand_revenue")
METHODS = ("seen", "run_rate", "trail7", "trail14", "trail28_dow")
CHECKPOINTS = (7, 14, 21)
HISTORY_DAYS = 28
TEST_START = date(2023, 1, 1)
SECOND_HALF_START = date(2023, 10, 1)
LOW_Q, HIGH_Q = 0.10, 0.90
BAND = (75.0, 85.0)

ROLLUP_DAYS = """
select series_id, date from staging.stg_conjura_mmm_daily where territory = 'All Territories'
"""

QUERIES = {
    "brand_spend": f"""
        with d as ({ROLLUP_DAYS}),
        s as (select series_id, date, sum(spend) as spend from staging.stg_conjura_mmm_channel group by 1, 2)
        select d.series_id as unit, d.date, coalesce(s.spend, 0) as value
        from d left join s using (series_id, date)
    """,
    "channel_spend": f"""
        with d as ({ROLLUP_DAYS}),
        c as (select distinct series_id, channel from staging.stg_conjura_mmm_channel where spend > 0),
        s as (select series_id, channel, date, spend from staging.stg_conjura_mmm_channel)
        select d.series_id || '/' || c.channel as unit, d.date, coalesce(s.spend, 0) as value
        from d join c using (series_id) left join s using (series_id, channel, date)
    """,
    "brand_revenue": """
        select series_id as unit, date, coalesce(net_value, 0) as value
        from staging.stg_conjura_mmm_daily where territory = 'All Territories'
    """,
}


@dataclass(frozen=True)
class UnitMonth:
    unit: str
    month: date
    start: int
    length: int


def load(con: duckdb.DuckDBPyConnection, kind: str) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    frame = con.execute(QUERIES[kind]).df()
    frame["date"] = pd.to_datetime(frame["date"]).dt.date
    units: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for unit, part in frame.sort_values(["unit", "date"]).groupby("unit", sort=False):
        days = part["date"].to_numpy()
        gaps = np.diff(days.astype("datetime64[D]")).astype(int)
        assert (gaps == 1).all(), f"{kind} {unit} has date gaps"
        units[str(unit)] = (days, part["value"].to_numpy(dtype=float))
    return units


def scored_months(days: np.ndarray, values: np.ndarray, unit: str) -> list[UnitMonth]:
    months: list[UnitMonth] = []
    first = days[0]
    i = 0
    while i < len(days):
        day = days[i]
        length = (pd.Timestamp(day) + pd.offsets.MonthEnd(0)).day
        if day.day == 1 and i + length <= len(days):
            complete = days[i + length - 1].month == day.month
            history = (day - first).days >= HISTORY_DAYS
            if complete and history and values[i : i + length].sum() > 0:
                months.append(UnitMonth(unit, day, i, length))
        i += 1
    return months


def weekday_remainder(values: np.ndarray, today: int, remaining: int) -> float:
    window = values[today - HISTORY_DAYS + 1 : today + 1]
    by_class = np.array([window[c::7].mean() for c in range(7)])
    offsets = np.arange(1, remaining + 1)
    return float(by_class[(HISTORY_DAYS - 1 + offsets) % 7].sum())


def forecasts(values: np.ndarray, m: UnitMonth) -> list[dict]:
    rows = []
    actual = float(values[m.start : m.start + m.length].sum())
    for d in range(1, m.length):
        today = m.start + d - 1
        seen = float(values[m.start : today + 1].sum())
        remaining = m.length - d
        rows.append(
            {
                "unit": m.unit,
                "month": m.month,
                "d": d,
                "length": m.length,
                "actual": actual,
                "seen": seen,
                "run_rate": seen / d * m.length,
                "trail7": seen + remaining * float(values[today - 6 : today + 1].mean()),
                "trail14": seen + remaining * float(values[today - 13 : today + 1].mean()),
                "trail28_dow": seen + weekday_remainder(values, today, remaining),
                "volatility": volatility(values[today - HISTORY_DAYS + 1 : today + 1]),
            }
        )
    return rows


def volatility(window: np.ndarray) -> float:
    mean = window.mean()
    return float(window.std() / mean) if mean > 0 else float("inf")


def replay(con: duckdb.DuckDBPyConnection, kind: str) -> pd.DataFrame:
    rows: list[dict] = []
    for unit, (days, values) in load(con, kind).items():
        for m in scored_months(days, values, unit):
            rows.extend(forecasts(values, m))
    frame = pd.DataFrame(rows)
    frame["test"] = frame["month"] >= TEST_START
    frame["half"] = np.where(frame["month"] >= SECOND_HALF_START, 2, 1)
    for method in METHODS:
        frame[f"ape_{method}"] = (frame[method] - frame["actual"]).abs() / frame["actual"] * 100
        frame[f"lr_{method}"] = log_ratio(frame["actual"], frame[method])
    return frame


def log_ratio(actual: pd.Series, forecast: pd.Series) -> pd.Series:
    with np.errstate(divide="ignore"):
        return pd.Series(
            np.log(actual.to_numpy()) - np.log(forecast.to_numpy()), index=actual.index
        )


@dataclass(frozen=True)
class Round:
    shown: tuple[str, ...]
    candidates: tuple[str, ...]
    stages: tuple[tuple[str, int, int], ...]
    choose_at_checkpoints: bool
    range_by_volatility: bool
    keys: tuple[str, ...] = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "keys", ("d", "tercile") if self.range_by_volatility else ("d",))


ROUND_ONE_METHODS = ("seen", "run_rate", "trail7", "trail28_dow")
ROUNDS = {
    1: Round(
        shown=ROUND_ONE_METHODS,
        candidates=ROUND_ONE_METHODS,
        stages=(("month", 1, 31),),
        choose_at_checkpoints=True,
        range_by_volatility=False,
    ),
    2: Round(
        shown=METHODS,
        candidates=("run_rate", "trail7", "trail14", "trail28_dow"),
        stages=(("early", 1, 10), ("mid", 11, 17), ("late", 18, 31)),
        choose_at_checkpoints=False,
        range_by_volatility=True,
    ),
}
TERCILES = ("low", "mid", "high")
MIN_TERCILE = 200


def choose(train: pd.DataFrame, rnd: Round) -> tuple[dict[str, str], dict[str, dict[str, float]]]:
    picks: dict[str, str] = {}
    medians: dict[str, dict[str, float]] = {}
    for name, lo, hi in rnd.stages:
        rows = train[(train["d"] >= lo) & (train["d"] <= hi)]
        if rnd.choose_at_checkpoints:
            rows = rows[rows["d"].isin(CHECKPOINTS)]
        medians[name] = {m: round(float(rows[f"ape_{m}"].median()), 2) for m in rnd.candidates}
        picks[name] = min(medians[name], key=lambda m: medians[name][m])
    return picks, medians


def stage_of(d: int, rnd: Round) -> str:
    return next(name for name, lo, hi in rnd.stages if lo <= d <= hi)


def with_choice(frame: pd.DataFrame, picks: dict[str, str], rnd: Round) -> pd.DataFrame:
    frame = frame.copy()
    frame["method"] = frame["d"].map(lambda d: picks[stage_of(int(d), rnd)])
    frame["forecast"] = np.nan
    for m in set(picks.values()):
        mask = frame["method"] == m
        frame.loc[mask, "forecast"] = frame.loc[mask, m]
    frame["ape_chosen"] = (frame["forecast"] - frame["actual"]).abs() / frame["actual"] * 100
    frame["lr_chosen"] = log_ratio(frame["actual"], frame["forecast"])
    return frame


def with_terciles(frame: pd.DataFrame) -> pd.DataFrame:
    cuts = frame[~frame["test"]].groupby("d")["volatility"].quantile([1 / 3, 2 / 3]).unstack()
    cuts.columns = ["cut_low", "cut_high"]
    frame = frame.join(cuts, on="d")
    v = frame["volatility"]
    frame["tercile"] = np.where(
        v <= frame["cut_low"], "low", np.where(v <= frame["cut_high"], "mid", "high")
    )
    return frame


def fit_ranges(train: pd.DataFrame, rnd: Round) -> pd.DataFrame:
    grouped = train.groupby(list(rnd.keys))["lr_chosen"]
    low = grouped.quantile(LOW_Q).fillna(grouped.quantile(LOW_Q, interpolation="lower"))
    high = grouped.quantile(HIGH_Q).fillna(grouped.quantile(HIGH_Q, interpolation="higher"))
    ranges = pd.DataFrame({"low": low, "high": high})
    assert ranges.notna().all().all(), "every stratum needs a defined range"
    return ranges


def covered(rows: pd.DataFrame, ranges: pd.DataFrame, rnd: Round) -> pd.Series:
    index = (
        pd.MultiIndex.from_frame(rows[list(rnd.keys)]) if len(rnd.keys) > 1 else pd.Index(rows["d"])
    )
    bounds = ranges.reindex(index).to_numpy()
    lr = rows["lr_chosen"].to_numpy()
    return pd.Series((lr >= bounds[:, 0]) & (lr <= bounds[:, 1]), index=rows.index)


def coverage(rows: pd.DataFrame, ranges: pd.DataFrame, rnd: Round) -> float:
    return round(float(covered(rows, ranges, rnd).mean() * 100), 1)


def checkpoint_table(test: pd.DataFrame, ranges: pd.DataFrame, rnd: Round) -> list[dict]:
    table = []
    for d in CHECKPOINTS:
        rows = test[test["d"] == d]
        entry: dict = {"d": d, "n": len(rows), "chosen_method": str(rows["method"].iloc[0])}
        for m in rnd.shown:
            entry[f"median_ape_{m}"] = round(float(rows[f"ape_{m}"].median()), 2)
        entry["median_ape_chosen"] = round(float(rows["ape_chosen"].median()), 2)
        entry["coverage"] = coverage(rows, ranges, rnd)
        if rnd.range_by_volatility:
            entry["terciles"] = {
                t: {
                    "n": int((rows["tercile"] == t).sum()),
                    "coverage": coverage(rows[rows["tercile"] == t], ranges, rnd),
                }
                for t in TERCILES
            }
        table.append(entry)
    return table


def in_band(value: float) -> bool:
    return BAND[0] <= value <= BAND[1]


def verdict(table: list[dict]) -> dict[str, bool]:
    beats = all(
        row["chosen_method"] != "run_rate" and row["median_ape_chosen"] < row["median_ape_run_rate"]
        for row in table
    )
    band = all(
        in_band(row["coverage"])
        and all(
            in_band(t["coverage"])
            for t in row.get("terciles", {}).values()
            if t["n"] >= MIN_TERCILE
        )
        for row in table
    )
    return {"beats_run_rate": beats, "coverage_in_band": band}


def by_volatility(test: pd.DataFrame, ranges: pd.DataFrame, rnd: Round) -> list[dict]:
    rows = test[test["d"] == 14].copy()
    rows["test_tercile"] = pd.qcut(
        rows["volatility"].rank(method="first"), 3, labels=list(TERCILES)
    )
    return [
        {
            "volatility": str(t),
            "n": len(part),
            "median_ape_chosen": round(float(part["ape_chosen"].median()), 2),
            "coverage": coverage(part, ranges, rnd),
        }
        for t, part in rows.groupby("test_tercile", observed=True)
    ]


def summarise(frame: pd.DataFrame, kind: str, rnd: Round) -> dict:
    frame = with_terciles(frame)
    picks, medians = choose(frame[~frame["test"]], rnd)
    frame = with_choice(frame, picks, rnd)
    train = frame[~frame["test"]]
    test = frame[frame["test"]]
    ranges = fit_ranges(train, rnd)
    whole = checkpoint_table(test, ranges, rnd)
    halves = {f"half_{h}": checkpoint_table(test[test["half"] == h], ranges, rnd) for h in (1, 2)}
    checks = verdict(whole)
    for name, table in halves.items():
        for check, ok in verdict(table).items():
            checks[f"{check}_{name}"] = ok
    at_checkpoints = ranges[ranges.index.get_level_values("d").isin(CHECKPOINTS)]
    return {
        "kind": kind,
        "units": int(frame["unit"].nunique()),
        "train_unit_months": int(train.groupby(["unit", "month"]).ngroups),
        "test_unit_months": int(test.groupby(["unit", "month"]).ngroups),
        "train_median_ape": medians,
        "picks": picks,
        "ranges": {
            str(key): [round(float(np.exp(r.low)), 3), round(float(np.exp(r.high)), 3)]
            for key, r in at_checkpoints.iterrows()
        },
        "test": whole,
        **halves,
        "test_by_volatility_d14": []
        if rnd.range_by_volatility
        else by_volatility(test, ranges, rnd),
        "checks": checks,
        "passes": all(checks.values()),
    }


def markdown(summary: dict, rnd: Round) -> str:
    lines = [
        f"## {summary['kind']}",
        "",
        f"{summary['units']} units, {summary['train_unit_months']} training and "
        f"{summary['test_unit_months']} test unit-months. Picks on training months: "
        + "; ".join(
            f"{stage} `{summary['picks'][stage]}` ("
            + ", ".join(f"{m} {v}" for m, v in medians.items())
            + ")"
            for stage, medians in summary["train_median_ape"].items()
        ),
        "",
    ]
    for name in ("test", "half_1", "half_2"):
        header = "| d | n | method | " + " | ".join(f"APE {m}" for m in rnd.shown)
        header += " | APE chosen | coverage |"
        if rnd.range_by_volatility:
            header += " low (n) | mid (n) | high (n) |"
        lines += [f"**{name}**", "", header, "|" + "---|" * (header.count("|") - 1)]
        for row in summary[name]:
            cells = " | ".join(str(row[f"median_ape_{m}"]) for m in rnd.shown)
            line = f"| {row['d']} | {row['n']} | {row['chosen_method']} | {cells} | {row['median_ape_chosen']} | {row['coverage']} |"
            if rnd.range_by_volatility:
                line += "".join(
                    f" {row['terciles'][t]['coverage']} ({row['terciles'][t]['n']}) |"
                    for t in TERCILES
                )
            lines.append(line)
        lines.append("")
    if summary["test_by_volatility_d14"]:
        lines += [
            "**volatility at d=14**",
            "",
            "| tercile | n | APE | coverage |",
            "|---|---|---|---|",
        ]
        for row in summary["test_by_volatility_d14"]:
            lines.append(
                f"| {row['volatility']} | {row['n']} | {row['median_ape_chosen']} | {row['coverage']} |"
            )
    lines += [
        "",
        "checks: "
        + ", ".join(f"{k}={'pass' if v else 'FAIL'}" for k, v in summary["checks"].items()),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Replay month-end pacing forecasts on Conjura and score them against each month's total."
    )
    parser.add_argument("--warehouse", default=str(get_settings().warehouse))
    parser.add_argument("--kind", action="append", choices=KINDS)
    parser.add_argument("--round", type=int, choices=sorted(ROUNDS), default=2)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    rnd = ROUNDS[args.round]
    con = duckdb.connect(args.warehouse, read_only=True)
    summaries = []
    for kind in args.kind or KINDS:
        summary = summarise(replay(con, kind), kind, rnd)
        summaries.append(summary)
        print(markdown(summary, rnd))
    if args.json:
        args.json.write_text(json.dumps(summaries, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
