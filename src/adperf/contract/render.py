from __future__ import annotations

from adperf.contract.types import Calibrated, ExplainPayload

from .types import AnyEnvelope


def _explain(p: ExplainPayload) -> list[str]:
    lines = [p.headline.text, *(f"  - {s.text}" for s in p.because)]
    lines += [f"  ! {s.text}" for s in p.caveats]
    if isinstance(p.track_record, Calibrated):
        lines.append(f"  Track record: {p.track_record.say.text}")
    return lines


def text_of(env: AnyEnvelope) -> str:
    data = env.data
    if isinstance(data, ExplainPayload):
        return "\n".join(_explain(data))
    raise TypeError(f"no text layout for {type(data).__name__}")
