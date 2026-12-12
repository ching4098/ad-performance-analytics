from __future__ import annotations

from collections.abc import Mapping, Sequence


def ordered_sums(
    exprs: Mapping[str, str], *, key: Sequence[str], prefix: str = ""
) -> dict[str, str]:
    order = ", ".join(prefix + column for column in key)
    fields = ", ".join(f"'{name}': {expr}" for name, expr in exprs.items())
    rows = f"list({{{fields}}} ORDER BY {order})"
    return {name: f"list_sum(list_transform({rows}, lambda x: x.{name}))" for name in exprs}
