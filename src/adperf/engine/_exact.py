from __future__ import annotations

SCALE = float(1 << 70)


def exact_sum(expr: str) -> str:
    return f"(CAST(sum(CAST(({expr}) * {SCALE!r} AS HUGEINT)) AS DOUBLE) / {SCALE!r})"
