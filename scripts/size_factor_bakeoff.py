from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from adperf import engine
from adperf.engine import calibration as cal

AGE = re.compile(r"age=(\d+)d")
HORIZON = re.compile(r"horizon=(\d+)")
AGE_EDGES = (0, 1, 3, 7, 14)
BAND_LOW, BAND_HIGH, MIN_STRATUM = 0.75, 0.85, 200


@dataclass(frozen=True)
class Variant:
    scope: str = "analysis"
    drop_floored: bool = False
    shrink_k: float | None = None
    skip_floored: bool = False
    age0_only: bool = False
    seen_only: bool = False


VARIANTS: dict[str, Variant] = {
    "shipped": Variant(),
    "none": Variant(scope="none"),
    "per_stratum": Variant(scope="stratum"),
    "age_band": Variant(scope="ageband"),
    "drop_floored": Variant(drop_floored=True),
    "age_band_drop_floored": Variant(scope="ageband", drop_floored=True),
    "stratum_shrunk_30": Variant(scope="stratum", shrink_k=30.0),
    "stratum_shrunk_100": Variant(scope="stratum", shrink_k=100.0),
    "stratum_shrunk_300": Variant(scope="stratum", shrink_k=300.0),
    "age_band_shrunk_100": Variant(scope="ageband", shrink_k=100.0),
    "stratum_shrunk_100_drop_floored": Variant(scope="stratum", drop_floored=True, shrink_k=100.0),
    "unfloored_only": Variant(drop_floored=True, skip_floored=True),
    "unfloored_stratum_shrunk_100": Variant(
        scope="stratum", drop_floored=True, skip_floored=True, shrink_k=100.0
    ),
    "age0_own": Variant(scope="stratum", age0_only=True),
    "age0_shrunk_30": Variant(scope="stratum", age0_only=True, shrink_k=30.0),
    "age0_shrunk_100": Variant(scope="stratum", age0_only=True, shrink_k=100.0),
    "age0_shrunk_300": Variant(scope="stratum", age0_only=True, shrink_k=300.0),
    "age0_seen_shrunk_30": Variant(scope="stratum", age0_only=True, seen_only=True, shrink_k=30.0),
    "age0_seen_shrunk_100": Variant(
        scope="stratum", age0_only=True, seen_only=True, shrink_k=100.0
    ),
    "age0_seen_shrunk_300": Variant(
        scope="stratum", age0_only=True, seen_only=True, shrink_k=300.0
    ),
}


def age_of(stratum: str) -> int | None:
    m = AGE.search(stratum)
    return int(m.group(1)) if m else None


def age_band(stratum: str) -> str:
    age = age_of(stratum)
    if age is None:
        return "-"
    top = max(i for i, e in enumerate(AGE_EDGES) if age >= e)
    return f"a{AGE_EDGES[top]}+"


def load(warehouse: Path) -> pd.DataFrame:
    con = duckdb.connect(str(warehouse))
    scored = sum(r.n for r in engine.track_record(con))
    scores = con.execute(
        "SELECT estimate_id, any_value(resolved_on) AS resolved_on, any_value(actual) AS actual "
        "FROM engine.score_memo WHERE actual IS NOT NULL GROUP BY 1"
    ).df()
    est = con.execute(
        "SELECT estimate_id, analysis, stratum, metric, as_of, events, raw_point, raw_lo, raw_hi, "
        "point, lo, hi, interval_level, t_date_from, "
        "CAST(json_extract_string(evidence, '$.date_to') AS DATE) AS evidence_to, "
        "baselines['naive'] AS naive FROM engine.estimates WHERE stratum IS NOT NULL"
    ).df()
    con.close()
    df = est.merge(scores, on="estimate_id", how="inner")
    if len(df) != scored:
        raise SystemExit(f"read {len(df)} scores, the engine's track record has {scored}")
    for c in ("as_of", "resolved_on", "t_date_from", "evidence_to"):
        df[c] = pd.to_datetime(df[c])
    return df.sort_values(["as_of", "estimate_id"]).reset_index(drop=True)


def prepare(df: pd.DataFrame) -> dict[str, np.ndarray]:
    metrics = [engine.Metric[m] for m in df.metric]
    events = [None if pd.isna(e) else float(e) for e in df.events]
    scale = [cal._scale(m, e, p) for m, e, p in zip(metrics, events, df.raw_point, strict=True)]
    kind = np.array([k for k, _ in scale])
    c = np.array([v for _, v in scale])
    p, lo, hi = (df[x].to_numpy(dtype=float) for x in ("raw_point", "raw_lo", "raw_hi"))
    down, up = cal._sides(kind, c, p, lo, hi)
    is_count = np.array([m.is_count for m in metrics])
    is_rate = np.array([cal._is_rate(m) for m in metrics])
    has_events = np.array([e is not None for e in events])
    band = np.array([cal.size_band(e) for e in events], dtype=object)
    plain_count = np.array([m.denominator is None for m in metrics])
    future = (df.t_date_from > df.evidence_to).to_numpy()
    floor = np.where(plain_count & ~future, df.naive.to_numpy(dtype=float), 0.0)
    return {
        "kind": kind,
        "c": c,
        "down": down,
        "up": up,
        "is_count": is_count,
        "is_rate": is_rate,
        "has_events": has_events,
        "band": band,
        "floor": floor,
        "ageband": np.array([age_band(s) for s in df.stratum], dtype=object),
    }


def fit_day(df, a, train: np.ndarray, variant: Variant):
    p = df.raw_point.to_numpy(dtype=float)
    actual = df.actual.to_numpy(dtype=float)
    level = df.interval_level.to_numpy(dtype=float)
    keys = list(zip(df.analysis.to_numpy()[train], df.stratum.to_numpy()[train], strict=True))
    groups: dict[tuple, list[int]] = defaultdict(list)
    for i, key in zip(np.flatnonzero(train), keys, strict=True):
        groups[key].append(i)
    by_stratum: dict[tuple, tuple[float, float, int]] = {}
    residual: list[tuple[tuple, str, str, float, bool]] = []
    for (analysis, stratum), idx in groups.items():
        idx = np.array(idx)
        n = len(idx)
        if n < cal.MIN_SCORED:
            by_stratum[(analysis, stratum)] = (1.0, 1.0, n)
            continue
        w = n / (n + cal.SHRINK)
        kind, c = a["kind"][idx], a["c"][idx]
        obs, pt = actual[idx], p[idx]
        bias = 1.0 if a["is_rate"][idx[0]] else cal._total_ratio(obs, pt, w)
        edge = obs
        if a["is_count"][idx[0]]:
            edge = cal._cell_edge(engine.Metric.CONVERSIONS, obs, bias * pt)
        gap = cal._h(kind, c, edge) - cal._h(kind, c, bias * pt)
        z = np.where(gap >= 0, gap / a["up"][idx], -gap / a["down"][idx])
        lv = float(level[idx[0]])
        widen = max(1.0 + (float(np.quantile(z, lv)) - 1.0) * w, 0.05)
        by_stratum[(analysis, stratum)] = (bias, widen, n)
        floored = widen <= 0.05
        for i, zi in zip(idx, z, strict=True):
            if a["has_events"][i]:
                residual.append(
                    ((analysis, stratum), a["band"][i], a["ageband"][i], zi / widen, floored)
                )
    factors = factor_table(residual, variant, df)
    return by_stratum, factors


def _quantile(ratios: list[float], level: float) -> float:
    return float(np.quantile(ratios, level))


def factor_table(residual, variant: Variant, df):
    levels = {a: float(v) for a, v in df.groupby("analysis").interval_level.first().items()}
    pooled: dict[tuple, list[float]] = defaultdict(list)
    child: dict[tuple, list[float]] = defaultdict(list)
    for (analysis, stratum), band, ageb, ratio, floored in residual:
        if variant.drop_floored and floored:
            continue
        pooled[(analysis, band)].append(ratio)
        if variant.age0_only and (stratum != "age=0d" if variant.seen_only else ageb != "a0+"):
            continue
        if variant.scope == "stratum":
            child[(analysis, stratum, band)].append(ratio)
        elif variant.scope == "ageband":
            child[(analysis, ageb, band)].append(ratio)
    out: dict[tuple, float] = {}
    base: dict[tuple, float] = {}
    for key, r in pooled.items():
        n = len(r)
        if n >= cal.MIN_SCORED:
            q = _quantile(r, levels[key[0]])
            base[key] = 1.0 + (q - 1.0) * n / (n + cal.SHRINK)
    if variant.scope == "none":
        return {}
    if variant.scope == "analysis":
        return base
    if variant.age0_only:
        out.update(base)
    for key, r in child.items():
        n = len(r)
        parent = base.get((key[0], key[2]), 1.0)
        if variant.shrink_k is None:
            if n >= cal.MIN_SCORED:
                q = _quantile(r, levels[key[0]])
                out[key] = 1.0 + (q - 1.0) * n / (n + cal.SHRINK)
        else:
            q = _quantile(r, levels[key[0]])
            out[key] = parent + (q - parent) * n / (n + variant.shrink_k)
    return out


def corrected(df, a, test: np.ndarray, by_stratum, factors, variant: Variant):
    idx = np.flatnonzero(test)
    bias = np.ones(len(idx))
    widen = np.ones(len(idx))
    analysis = df.analysis.to_numpy()[idx]
    stratum = df.stratum.to_numpy()[idx]
    band = a["band"][idx]
    ageb = a["ageband"][idx]
    for j, (an, st) in enumerate(zip(analysis, stratum, strict=True)):
        b, w, n = by_stratum.get((an, st), (1.0, 1.0, 0))
        if n < cal.MIN_SCORED:
            continue
        fallback = factors.get((an, band[j]), 1.0) if variant.age0_only else 1.0
        if variant.skip_floored and w <= 0.05:
            f = 1.0
        elif variant.scope == "stratum":
            f = factors.get((an, st, band[j]), fallback)
        elif variant.scope == "ageband":
            f = factors.get((an, ageb[j], band[j]), 1.0)
        elif variant.scope == "none":
            f = 1.0
        else:
            f = factors.get((an, band[j]), 1.0)
        bias[j], widen[j] = b, max(w * f, 0.05)
    p = df.raw_point.to_numpy(dtype=float)[idx]
    rlo = df.raw_lo.to_numpy(dtype=float)[idx]
    rhi = df.raw_hi.to_numpy(dtype=float)[idx]
    kind, c = a["kind"][idx], a["c"][idx]
    floor = a["floor"][idx]
    centre = cal._h(kind, c, p * bias)
    point = np.maximum(p * bias, floor)
    lo = np.where(
        floor > (lo_raw := cal._inv(kind, c, centre - a["down"][idx] * widen)), floor, lo_raw
    )
    hi = cal._inv(kind, c, centre + a["up"][idx] * widen)
    lo = np.where(point < lo, point, lo)
    hi = np.where(point > hi, point, hi)
    count = a["is_count"][idx]
    lo = np.where(count, np.where(np.floor(lo + 1e-9) < point, np.floor(lo + 1e-9), point), lo)
    hi = np.where(
        count, np.where(np.ceil(hi - 1e-9) > point, np.ceil(hi - 1e-9), hi * 0 + point), hi
    )
    ident = ((bias == 1.0) & (widen == 1.0)) | ((rlo == p) & (p == rhi))
    return (
        np.where(ident, p, point),
        np.where(ident, rlo, lo),
        np.where(ident, rhi, hi),
    )


def simulate(df: pd.DataFrame, a: dict, variant: Variant) -> pd.DataFrame:
    n = len(df)
    c_point, c_lo, c_hi = np.empty(n), np.empty(n), np.empty(n)
    as_of = df.as_of.to_numpy()
    resolved = df.resolved_on.to_numpy()
    for day in np.unique(as_of):
        train = (as_of < day) & (resolved <= day)
        test = as_of == day
        by_stratum, factors = fit_day(df, a, train, variant) if train.any() else ({}, {})
        pt, lo, hi = corrected(df, a, test, by_stratum, factors, variant)
        c_point[test], c_lo[test], c_hi[test] = pt, lo, hi
    return df.assign(c_point=c_point, c_lo=c_lo, c_hi=c_hi)


def covers(lo, hi, x) -> np.ndarray:
    return cal._covers(
        np.asarray(lo, dtype=float), np.asarray(hi, dtype=float), np.asarray(x, dtype=float)
    )


def table(r: pd.DataFrame) -> dict:
    r = r.assign(
        hit=covers(r.c_lo, r.c_hi, r.actual),
        horizon=[int(m.group(1)) if (m := HORIZON.search(x)) else 0 for x in r.analysis],
        age=[age_of(s) for s in r.stratum],
        kind=[x.split("@")[0] for x in r.analysis],
    )
    out: dict = {"rows": len(r)}
    delay = r[(r.kind == "delay_forecast")]
    per_age = {}
    for (h, age), g in delay[~delay.stratum.str.contains("none_seen")].groupby(["horizon", "age"]):
        per_age[f"{int(h)}d|age{int(age)}"] = {
            "n": len(g),
            "coverage": float(g.hit.mean()),
            "error": float((g.c_point - g.actual).abs().sum() / max(g.actual.sum(), 1.0)),
            "sum_ratio": float(g.c_point.sum() / max(g.actual.sum(), 1e-9)),
        }
    out["per_age_seen"] = per_age
    strata = []
    for (an, st), g in r.groupby(["analysis", "stratum"]):
        if len(g) >= MIN_STRATUM and not an.startswith("segment_ranking"):
            strata.append((an, st, len(g), float(g.hit.mean())))
    out["strata"] = strata
    scope = r[r.kind != "segment_ranking"]
    out["all"] = {
        "coverage": float(scope.hit.mean()),
        "error": float((scope.c_point - scope.actual).abs().sum() / max(scope.actual.sum(), 1.0)),
        "sum_ratio": float(scope.c_point.sum() / max(scope.actual.sum(), 1e-9)),
    }
    return out


def run_variant(args: tuple[str, str]) -> tuple[str, dict, int]:
    name, cache = args
    df = pd.read_parquet(cache)
    a = prepare(df)
    r = simulate(df, a, VARIANTS[name])
    mismatch = int((~covers(r.lo, r.hi, r.actual) != ~covers(r.c_lo, r.c_hi, r.actual)).sum())
    exact = np.isclose(r.c_lo, r.lo, rtol=1e-6, atol=1e-6) & np.isclose(
        r.c_hi, r.hi, rtol=1e-6, atol=1e-6
    )
    result = table(r)
    result["logged_range_mismatch"] = int((~exact).sum())
    result["logged_coverage_flips"] = mismatch
    return name, result, len(df)


def age_groups(keys: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for k in keys:
        h, age = int(k.split("d|")[0]), int(k.split("age")[1])
        if h == 7 or age < 3:
            label = f"{h}d age {age}"
        elif h == 30:
            label = f"30d age {3 if age < 7 else 7 if age < 14 else 14}+"
        out.setdefault(label, []).append(k)
    return out


def pooled_cov(res: dict, keys: list[str]) -> float:
    n = sum(res["per_age_seen"][k]["n"] for k in keys)
    return sum(res["per_age_seen"][k]["coverage"] * res["per_age_seen"][k]["n"] for k in keys) / n


def band_state(cov: float) -> str:
    return "below" if cov < BAND_LOW else "above" if cov > BAND_HIGH else "in"


def render(dataset: str, results: dict[str, dict]) -> str:
    base = results["shipped"]
    lines = [f"## {dataset}", ""]
    horizons = sorted({k.split("|")[0] for k in base["per_age_seen"]}, key=lambda s: int(s[:-1]))
    head = "| Variant | " + " | ".join(f"{h} age 0 cov" for h in horizons)
    head += " | strata in band | in to out | out to in | below band | error | sum ratio | replay mismatch |"
    lines += [head, "|" + "---|" * (head.count("|") - 1)]
    for name, res in results.items():
        age0 = [
            res["per_age_seen"].get(f"{h}|age0", {}).get("coverage", float("nan")) for h in horizons
        ]
        state = {(a, s): band_state(c) for a, s, _, c in res["strata"]}
        was = {(a, s): band_state(c) for a, s, _, c in base["strata"]}
        keys = state.keys() & was.keys()
        leaving = sum(was[k] == "in" and state[k] != "in" for k in keys)
        entering = sum(was[k] != "in" and state[k] == "in" for k in keys)
        inband = sum(v == "in" for v in state.values())
        below = sum(v == "below" for v in state.values())
        lines.append(
            f"| {name} | "
            + " | ".join(f"{100 * c:.1f}" for c in age0)
            + f" | {inband} of {len(state)} | {leaving} | {entering} | {below}"
            + f" | {100 * res['all']['error']:.2f} | {res['all']['sum_ratio']:.4f}"
            + f" | {res['logged_range_mismatch']} |"
        )
    lines += ["", "Corrected coverage per seen-so-far age, delay forecasts:", ""]
    keys = sorted(
        base["per_age_seen"], key=lambda k: (int(k.split("d|")[0]), int(k.split("age")[1]))
    )
    lines += ["", "Corrected coverage by seen-so-far age group, delay forecasts:", ""]
    groups = age_groups(keys)
    lines += ["| Variant | " + " | ".join(groups) + " |", "|" + "---|" * (len(groups) + 1)]
    for name, res in results.items():
        cells = [f"{100 * pooled_cov(res, ks):.1f}" for ks in groups.values()]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += ["", "Weighted error and sum ratio per age against shipped:", ""]
    for name, res in results.items():
        d_err = max(
            abs(res["per_age_seen"][k]["error"] - base["per_age_seen"][k]["error"]) for k in keys
        )
        d_sum = max(
            abs(res["per_age_seen"][k]["sum_ratio"] - base["per_age_seen"][k]["sum_ratio"])
            for k in keys
        )
        lines.append(f"- {name}: error differs by at most {d_err:.6f}, sum ratio by {d_sum:.6f}")
    lines += [
        "",
        "Strata outside 75 to 85 percent that the variant moves (>=200 forecasts), worst below band:",
        "",
    ]
    for name, res in results.items():
        worst = sorted(res["strata"], key=lambda s: s[3])[:3]
        lines.append(
            f"- {name}: "
            + "; ".join(
                f"{s[0].split('[')[0]}[{s[0].split('[')[-1][:-1] if '[' in s[0] else ''}] {s[1]} {100 * s[3]:.1f}"
                for s in worst
            )
        )
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Replay the size-factor shapes offline on a replayed ledger and print the"
        " coverage, error and sum-ratio table for each. Pass a copy of the replay warehouse:"
        " scoring writes engine.score_memo."
    )
    ap.add_argument("warehouse", type=Path)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--name", default="dataset")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if not args.cache.exists():
        load(args.warehouse).to_parquet(args.cache)
    names = args.variants.split(",")
    if "shipped" not in names:
        names.insert(0, "shipped")
    with ProcessPoolExecutor() as pool:
        done = {n: r for n, r, _ in pool.map(run_variant, [(n, str(args.cache)) for n in names])}
    results = {n: done[n] for n in names}
    text = render(args.name, results)
    print(text)
    if args.out:
        args.out.write_text(json.dumps(results, indent=1, default=str))


if __name__ == "__main__":
    main()
