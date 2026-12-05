from __future__ import annotations

from typing import TYPE_CHECKING

from adperf.contract.types import CONTRACT_VERSION, Envelope, ExplainPayload

from . import _ledger, _say
from ._ledger import ensure_schema

if TYPE_CHECKING:
    import duckdb


def explain_view(con: duckdb.DuckDBPyConnection, estimate_id: str) -> Envelope[ExplainPayload]:
    ensure_schema(con)
    est = _ledger.get_estimate(con, estimate_id)
    quality = _ledger.upload_quality(con, est.finding.evidence.upload_ids)
    return Envelope[ExplainPayload](
        contract=CONTRACT_VERSION,
        command="explain",
        as_of=est.as_of,
        data=_say.explanation_of(est, quality.issues),
    )
