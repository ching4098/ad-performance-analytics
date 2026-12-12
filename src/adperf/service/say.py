from __future__ import annotations

from adperf.contract.types import DecisionOutcome, JobKind, JobState, Say, Verdict

_WAITING: dict[JobKind, str] = {
    "commit_upload": "Waiting to write the upload.",
    "decide": "Waiting to record your decision.",
    "recompute": "Waiting to update the answer.",
}
_RUNNING: dict[JobKind, str] = {
    "commit_upload": "Writing the upload.",
    "decide": "Recording your decision.",
    "recompute": "Updating the answer.",
}


def job_say(kind: JobKind, state: JobState, detail: Say | None) -> Say:
    if detail is not None:
        return detail
    text = {
        "queued": _WAITING[kind],
        "running": _RUNNING[kind],
        "done": "Done.",
        "failed": "The job did not finish.",
    }[state]
    return Say(code=f"job.{state}", text=text)


def failed(reason: str) -> Say:
    return Say(code="job.failed", text=reason)


def refusal(code: str, text: str) -> Say:
    return Say(code=f"service.{code}", text=text)


STOPPING = Say(code="service.stopping", text="The service is stopping.")


def decision(verdict: Verdict, outcome: DecisionOutcome = "recorded") -> Say:
    if outcome == "already_recorded":
        return Say(code="decision.already_recorded", text=f"Already {verdict}: nothing changed.")
    if verdict == "pending":
        return Say(code="decision.undone", text="Undone: the advice is waiting again.")
    return Say(code="decision.recorded", text=f"Recorded: {verdict}.")
