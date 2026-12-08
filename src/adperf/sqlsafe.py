from __future__ import annotations

MAX_SAMPLE_ROWS = 10_000_000
MAX_SEED = 2**31 - 1


def quote_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _whole(value: object, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be a whole number from {low:,} to {high:,}, got {value!r}")
    return value


def sample_clause(limit: int, seed: int = 0) -> str:
    rows = _whole(limit, "limit", 1, MAX_SAMPLE_ROWS)
    fixed = _whole(seed, "seed", 0, MAX_SEED)
    return f" USING SAMPLE reservoir({rows} ROWS) REPEATABLE ({fixed})"
