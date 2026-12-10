from __future__ import annotations

import argparse
import json
import math
from datetime import timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from replay_conjura import pick_series
from revenue_changes import (
    FIRST_END,
    HISTORY_DAYS,
    MATURE_LAG,
    MIN_PAIR,
    SHIFTS,
    STEP,
    WINDOW,
    load,
    size_band,
    wide,
)

from adperf.config import get_settings
from adperf.engine import change_noise

MODELS = ("base", "two_term", "per_series")
MEASURES = ("purchases", "revenue")
JUDGED_SAMPLE, JUDGED_SEED = 40, 0
SHRINK_WINDOWS = 13
ALTERNATIONS = 50
MAX_P1 = 0.10
BAND_RANGE = (0.06, 0.12)
MIN_BAND = 200


def holdout(source: Path) -> list[str]:
    everything = pick_series(source, 0, JUDGED_SEED)
    judged = set(pick_series(source, JUDGED_SAMPLE, JUDGED_SEED))
    return [s for s in everything if s not in judged]


def windows(values: pd.DataFrame, n: int) -> tuple[np.ndarray, np.ndarray]:
    x = values.to_numpy()
    ss, means = [], []
    for end in range(x.shape[1], n - 1, -n):
        w = x[:, end - n : end]
        m = w.mean(axis=1)
        keep = m >= 2
        ss.append(((w - m[:, None]) ** 2).sum(axis=1)[keep])
        means.append(m[keep])
    if not ss:
        return np.empty(0), np.empty(0)
    return np.concatenate(ss), np.concatenate(means)


def two_term(values: pd.DataFrame, n: int) -> tuple[float, float]:
    ss, m = windows(values, n)
    k = n - 1
    if len(m) < 4:
        return 1.0, 0.0
    q = change_noise._chi2_median(k) / k
    split = np.median(m)
    lo, hi = m <= split, m > split
    a, phi = 1.0, 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        for _ in range(ALTERNATIONS):
            new_phi = change_noise._fit_excess(ss[hi], a * k * m[hi], k * m[hi] ** 2, q)
            new_phi = 0.0 if math.isnan(new_phi) else new_phi
            new_a = change_noise._fit_excess(ss[lo], new_phi * k * m[lo] ** 2, k * m[lo], q)
            new_a = a if math.isnan(new_a) else new_a
            done = abs(new_a - a) < 1e-6 and abs(new_phi - phi) < 1e-9
            a, phi = new_a, new_phi
            if done:
                break
    return a, phi


def per_series(values: pd.DataFrame, n: int, pooled: float) -> dict[str, float]:
    out = {}
    for key in values.index:
        row = values.loc[[key]]
        _, m = windows(row, n)
        own = change_noise._day_dispersion(row, n)
        w = len(m) / (len(m) + SHRINK_WINDOWS)
        out[key] = w * own + (1 - w) * pooled
    return out


def z_score(a: np.ndarray, b: np.ndarray, coef: np.ndarray, phi: np.ndarray) -> np.ndarray:
    m = (a + b) / 2
    return np.log((b + 0.5) / (a + 0.5)) / np.sqrt(2 * coef / (m + 0.5) + 2 * phi / WINDOW)


def pairs(frame: pd.DataFrame) -> pd.DataFrame:
    purchases, revenue = wide(frame, "purchases"), wide(frame, "revenue")
    first, last = purchases.columns.min(), purchases.columns.max()
    rows = []
    for end in range(FIRST_END, (last - first).days - MATURE_LAG + 1, STEP):
        cur_to = first + timedelta(days=end)
        cur_from = cur_to - timedelta(days=WINDOW - 1)
        prev_from = cur_from - timedelta(days=WINDOW)
        if prev_from < first:
            continue
        hist = slice(
            max(prev_from - timedelta(days=HISTORY_DAYS), first), cur_from - timedelta(days=1)
        )
        span = pd.date_range(prev_from, cur_to)
        hist_p = purchases.loc[:, hist]
        active = hist_p.notna().any(axis=1)
        aov = revenue.loc[active, hist].sum(axis=1) / hist_p.loc[active].sum(axis=1)
        aov = aov[np.isfinite(aov) & (aov > 0)]
        units = {
            "purchases": purchases.loc[aov.index],
            "revenue": revenue.loc[aov.index].div(aov, axis=0),
        }
        for measure, values in units.items():
            history = values.loc[:, hist].fillna(0.0)
            pooled = change_noise._day_dispersion(history, WINDOW)
            coef_two, phi_two = two_term(history, WINDOW)
            own = per_series(history, WINDOW, pooled)
            window = values.loc[:, span]
            for key, x in window.iterrows():
                x = x.to_numpy()
                if np.isnan(x).any():
                    continue
                rows.append(
                    {
                        "end": end,
                        "series_id": key,
                        "measure": measure,
                        "a": float(x[0::2].sum()),
                        "b": float(x[1::2].sum()),
                        "coef_base": 1.0,
                        "phi_base": pooled,
                        "coef_two_term": coef_two,
                        "phi_two_term": phi_two,
                        "coef_per_series": 1.0,
                        "phi_per_series": own[key],
                    }
                )
    out = pd.DataFrame(rows)
    out = out[(out["a"] + out["b"]) >= MIN_PAIR].reset_index(drop=True)
    for model in MODELS:
        coef, phi = out[f"coef_{model}"].to_numpy(), out[f"phi_{model}"].to_numpy()
        a, b = out["a"].to_numpy(), out["b"].to_numpy()
        out[f"flag_{model}"] = np.abs(z_score(a, b, coef, phi)) > change_noise.Z_FLAG
        for shift in SHIFTS:
            z = z_score(a, b * shift, coef, phi)
            out[f"found_{model}_{shift}"] = (
                (z > change_noise.Z_FLAG) if shift > 1 else (z < -change_noise.Z_FLAG)
            )
    out["band"] = (out["a"] + out["b"]).map(size_band)
    return out


def summarise(out: pd.DataFrame) -> dict:
    result: dict = {}
    for model in MODELS:
        per_measure: dict[str, Any] = {}
        for measure in MEASURES:
            d = out[out["measure"] == measure]
            bands = {
                band: {"n": len(g), "p1": float(g[f"flag_{model}"].mean())}
                for band, g in d.groupby("band")
            }
            per_measure[measure] = {
                "n": len(d),
                "p1": float(d[f"flag_{model}"].mean()),
                "found": {s: float(d[f"found_{model}_{s}"].mean()) for s in SHIFTS},
                "bands": bands,
                "median_coef": float(d[f"coef_{model}"].median()),
                "median_phi": float(d[f"phi_{model}"].median()),
            }
        rev, pur = per_measure["revenue"], per_measure["purchases"]
        judged_bands = [v for v in rev["bands"].values() if v["n"] >= MIN_BAND]
        bands_ok = all(BAND_RANGE[0] <= v["p1"] <= BAND_RANGE[1] for v in judged_bands)
        passes = rev["p1"] <= MAX_P1 and bands_ok and pur["p1"] <= MAX_P1
        result[model] = {
            **per_measure,
            "revenue_overall_ok": rev["p1"] <= MAX_P1,
            "revenue_bands_ok": bands_ok,
            "purchases_guard_ok": pur["p1"] <= MAX_P1,
            "passes": passes,
            "detection": float(np.mean(list(rev["found"].values()))),
        }
    candidates = [m for m in MODELS[1:] if result[m]["passes"]]
    chosen = max(candidates, key=lambda m: result[m]["detection"]) if candidates else None
    return {"models": result, "chosen": chosen}


def markdown(label: str, s: dict) -> str:
    lines = [f"### {label}", ""]
    lines.append(
        "| Model | Measure | P1 | Pairs | Finds +20% | Finds -20% | Median a | Median phi |"
    )
    lines.append("|---|---|---|---|---|---|---|---|")
    for model in MODELS:
        for measure in MEASURES:
            r = s["models"][model][measure]
            lines.append(
                f"| {model} | {measure} | {r['p1']:.1%} | {r['n']:,} | {r['found'][1.2]:.1%} "
                f"| {r['found'][0.8]:.1%} | {r['median_coef']:.2f} | {r['median_phi']:.4f} |"
            )
    lines.append("")
    for model in MODELS:
        m = s["models"][model]
        bands = "; ".join(
            f"{b} {v['p1']:.1%} (n {v['n']:,})" for b, v in m["revenue"]["bands"].items()
        )
        lines.append(
            f"- `{model}` revenue P1 by band: {bands}. Overall ok: "
            f"{'yes' if m['revenue_overall_ok'] else 'no'}, bands ok: "
            f"{'yes' if m['revenue_bands_ok'] else 'no'}, purchase guard ok: "
            f"{'yes' if m['purchases_guard_ok'] else 'no'}. "
            f"{'**Passes**' if m['passes'] else 'Fails'}."
        )
    lines.append("")
    lines.append(f"- Chosen: **{s['chosen'] or 'none'}**.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Size-aware noise terms for revenue change detection on the Conjura holdout."
    )
    parser.add_argument("--warehouse", type=Path, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    source = args.warehouse or get_settings().warehouse_path
    series = holdout(source)
    summary = summarise(pairs(load(source, series)))
    label = f"{len(series)} holdout series"
    print(json.dumps(summary, indent=2, default=str) if args.json else markdown(label, summary))


if __name__ == "__main__":
    main()
