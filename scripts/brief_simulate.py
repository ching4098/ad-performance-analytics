"""Approve every brief item day by day through the shipped engine, then read the follow-ups.

Runs on a COPY of a replay warehouse (it writes decisions). Every number comes from the
replay's real data. The outcome is observational: nobody moved volume in the replay, so
a follow-up says whether the predicted gap between two segments held, not what acting on
it would have caused (docs/findings/2026-11-brief-and-follow-up.md).

Usage: python scripts/brief_simulate.py WAREHOUSE_COPY --max-day 23 [--limit 5]
"""

from __future__ import annotations

import argparse
import time
from datetime import timedelta
from pathlib import Path

import duckdb
import numpy as np

from adperf import engine


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("warehouse", type=Path)
    ap.add_argument("--max-day", type=int, required=True)
    ap.add_argument("--limit", type=int, default=5)
    args = ap.parse_args()
    con = duckdb.connect(str(args.warehouse))
    con.execute("DELETE FROM engine.decisions")
    first = con.execute("SELECT min(as_of) FROM engine.estimates").fetchone()[0]
    last = con.execute("SELECT max(as_of) FROM engine.estimates").fetchone()[0]
    held_back, seconds = [], []
    for d in range(args.max_day + 1):
        day = first + timedelta(days=d)
        started = time.perf_counter()
        b = engine.brief(con, as_of=day, limit=args.limit)
        seconds.append(time.perf_counter() - started)
        held_back.append(b.held_back)
        for p in b.items:
            engine.decide(con, p.recommendation.recommendation_id, "approved", as_of=day)
        if d == 0:
            print("\n".join(engine.brief_lines(b)))
    ups = engine.follow_ups(con, as_of=last)
    done = [u for u in ups if u.resolved]
    pred = np.array([u.pick.effect for u in done])
    real = np.array([u.effect_actual for u in done])
    inside = [u.pick.effect_range[0] <= u.effect_actual <= u.pick.effect_range[1] for u in done]
    print(
        f"approved {len(ups)}, resolved {len(done)}, held {np.mean(real > 0):.3f}, "
        f"range coverage {np.mean(inside):.3f}, below range "
        f"{np.mean([u.effect_actual < u.pick.effect_range[0] for u in done]):.3f}, "
        f"predicted {pred.sum():,.0f}, realised {real.sum():,.0f}, "
        f"ratio {real.sum() / pred.sum():.3f}, median ratio {np.median(real / pred):.3f}, "
        f"median held back {np.median(held_back):.0f}"
    )
    print(
        f"brief seconds: first {seconds[0]:.1f}, median {np.median(seconds):.1f}, "
        f"last {seconds[-1]:.1f}"
    )
    started = time.perf_counter()
    b = engine.brief(con, as_of=first + timedelta(days=args.max_day + 7), limit=args.limit)
    print(f"brief 7 days after the last approval ({time.perf_counter() - started:.1f} s):")
    print("\n".join(engine.brief_lines(b)))


if __name__ == "__main__":
    main()
