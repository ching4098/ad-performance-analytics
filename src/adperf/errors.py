from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from enum import StrEnum
from typing import NamedTuple

from adperf.contract.types import Code, Empty, NextStep, RefusalPayload, Say

ENVIRONMENT_PREFIXES = ("ledger_", "config_", "service_")


class EmptyLedger(ValueError):
    def __init__(self, text: str, empty: Empty | None = None) -> None:
        super().__init__(text)
        self.empty = empty


class AllRetracted(EmptyLedger):
    def __init__(self, text: str, since: date) -> None:
        super().__init__(text)
        self.since = since


class Unanswered(ValueError):
    def __init__(self, say: Say) -> None:
        super().__init__(say.text)
        self.say = say


class NextStepKind(StrEnum):
    correct_input = "correct_input"
    choose_file = "choose_file"
    export_again = "export_again"
    split_file = "split_file"
    choose_platform = "choose_platform"
    preview_again = "preview_again"
    list_recommendations = "list_recommendations"
    undo_decision = "undo_decision"
    wait_and_retry = "wait_and_retry"
    stop_service = "stop_service"
    start_service = "start_service"
    reset_service_file = "reset_service_file"
    fix_setting = "fix_setting"
    free_space = "free_space"
    make_writable = "make_writable"
    move_ledger_aside = "move_ledger_aside"
    update_adperf = "update_adperf"
    create_ledger = "create_ledger"
    map_headers = "map_headers"


STEPS: Mapping[NextStepKind, NextStep] = {
    NextStepKind.map_headers: NextStep(
        label="Map the file's headers with a mapping file",
        command="adperf ingest upload FILE --mapping MAPPING.yaml",
    ),
    NextStepKind.correct_input: NextStep(label="Correct the input and try again", command=""),
    NextStepKind.choose_file: NextStep(
        label="Choose a different export file", command="adperf ingest upload FILE"
    ),
    NextStepKind.export_again: NextStep(
        label="Export the file again from the ad platform", command="adperf ingest upload FILE"
    ),
    NextStepKind.split_file: NextStep(
        label="Split the export into smaller files", command="adperf ingest upload FILE"
    ),
    NextStepKind.choose_platform: NextStep(
        label="Choose the platform the export came from",
        command="adperf ingest upload FILE --platform NAME",
    ),
    NextStepKind.preview_again: NextStep(
        label="Preview the upload again", command="adperf ingest upload FILE"
    ),
    NextStepKind.list_recommendations: NextStep(
        label="List the recommendations", command="adperf brief"
    ),
    NextStepKind.undo_decision: NextStep(
        label="Undo the decision first", command="adperf recommend undo ID"
    ),
    NextStepKind.wait_and_retry: NextStep(label="Wait a moment and try again", command=""),
    NextStepKind.stop_service: NextStep(label="Stop the service", command="adperf service stop"),
    NextStepKind.start_service: NextStep(label="Start the service", command="adperf serve"),
    NextStepKind.reset_service_file: NextStep(
        label="Remove service.json and start the service again", command="adperf serve"
    ),
    NextStepKind.fix_setting: NextStep(label="Correct the setting and try again", command=""),
    NextStepKind.free_space: NextStep(label="Free disk space and try again", command=""),
    NextStepKind.make_writable: NextStep(
        label="Make the data folder writable or choose another one", command=""
    ),
    NextStepKind.move_ledger_aside: NextStep(
        label="Move ledger.duckdb aside and upload the original exports again",
        command="adperf ingest upload FILE",
    ),
    NextStepKind.update_adperf: NextStep(label="Update adperf", command=""),
    NextStepKind.create_ledger: NextStep(
        label="Upload an export to create the ledger", command="adperf ingest upload FILE"
    ),
}


class Rule(NamedTuple):
    status: int
    exit: int
    template: str
    step: NextStepKind


RULES: Mapping[Code, Rule] = {
    Code.bad_day: Rule(
        400, 2, "{detail} Use a day written like 2026-03-02.", NextStepKind.correct_input
    ),
    Code.future_day: Rule(
        400, 2, "{detail} Use a day that has already happened.", NextStepKind.correct_input
    ),
    Code.since_after_answer: Rule(
        400,
        2,
        "{detail} Choose a start day on or before the day the answer is for.",
        NextStepKind.correct_input,
    ),
    Code.bad_number: Rule(
        400, 2, "{detail} Correct the number and try again.", NextStepKind.correct_input
    ),
    Code.out_of_range: Rule(
        400, 2, "{detail} Use a value inside the allowed range.", NextStepKind.correct_input
    ),
    Code.bad_id: Rule(
        400, 2, "{detail} Copy the id exactly as it was shown.", NextStepKind.correct_input
    ),
    Code.bad_text: Rule(
        400, 2, "{detail} Correct the text and try again.", NextStepKind.correct_input
    ),
    Code.bad_choice: Rule(
        400, 2, "{detail} Choose one of the listed values.", NextStepKind.correct_input
    ),
    Code.bad_body: Rule(
        400, 2, "{detail} Send a request the service can read.", NextStepKind.correct_input
    ),
    Code.unknown_recommendation: Rule(
        404,
        2,
        "{detail} Choose a recommendation from the current list.",
        NextStepKind.list_recommendations,
    ),
    Code.unknown_upload: Rule(
        409, 2, "{detail} Preview the upload again before writing it.", NextStepKind.preview_again
    ),
    Code.already_decided: Rule(
        409, 2, "{detail} Undo that decision before recording another.", NextStepKind.undo_decision
    ),
    Code.unreadable_file: Rule(
        400, 2, "{detail} Choose a file adperf can read.", NextStepKind.choose_file
    ),
    Code.binary_file: Rule(
        400,
        2,
        "{detail} Export the data as a CSV or text file.",
        NextStepKind.export_again,
    ),
    Code.empty_file: Rule(
        400,
        2,
        "{detail} Export the data again with at least one day of rows.",
        NextStepKind.export_again,
    ),
    Code.file_too_large: Rule(
        413, 2, "{detail} Export a shorter date range.", NextStepKind.split_file
    ),
    Code.upload_blocked: Rule(
        409, 1, "{detail} Nothing is written until the file is fixed.", NextStepKind.choose_platform
    ),
    Code.ledger_missing: Rule(
        409, 1, "{detail} Create the ledger by uploading an export.", NextStepKind.create_ledger
    ),
    Code.ledger_corrupt: Rule(
        409, 1, "{detail} Move the damaged ledger aside.", NextStepKind.move_ledger_aside
    ),
    Code.ledger_locked: Rule(
        503,
        1,
        "{detail} Wait for it to finish, or stop the service with `adperf service stop`.",
        NextStepKind.stop_service,
    ),
    Code.ledger_read_only: Rule(
        409, 1, "{detail} The data folder cannot be written.", NextStepKind.make_writable
    ),
    Code.ledger_too_old: Rule(
        409, 1, "{detail} The ledger could not be brought up to date.", NextStepKind.update_adperf
    ),
    Code.ledger_too_new: Rule(
        409, 1, "{detail} This ledger was written by a newer adperf.", NextStepKind.update_adperf
    ),
    Code.ledger_full: Rule(503, 1, "{detail} The disk is full.", NextStepKind.free_space),
    Code.config_invalid: Rule(409, 1, "{detail}", NextStepKind.fix_setting),
    Code.service_not_running: Rule(
        503, 1, "{detail} The adperf service is not running.", NextStepKind.start_service
    ),
    Code.service_state_corrupt: Rule(
        409, 1, "{detail} The service file is damaged.", NextStepKind.reset_service_file
    ),
}


def family(code: Code) -> str:
    return "env" if code.startswith(ENVIRONMENT_PREFIXES) else "input"


class Refusal(ValueError):
    code: Code
    field: str
    say: Say
    next_steps: tuple[NextStep, ...]

    def __init__(
        self,
        code: Code,
        detail: str = "",
        *,
        field: str = "",
        text: str | None = None,
        step: NextStepKind | None = None,
    ) -> None:
        rule = RULES[code]
        shown = text if text is not None else rule.template.format(detail=detail).strip()
        super().__init__(shown)
        self.code = code
        self.field = field
        self.say = Say(code=f"{family(code)}.{code}", text=shown)
        self.next_steps = (STEPS[step or rule.step],)

    @property
    def status(self) -> int:
        return RULES[self.code].status

    @property
    def exit(self) -> int:
        return RULES[self.code].exit

    def payload(self) -> RefusalPayload:
        return RefusalPayload(
            code=self.say.code,
            text=self.say.text,
            kind=self.code,
            field=self.field,
            next_steps=list(self.next_steps),
        )

    @classmethod
    def from_payload(cls, payload: RefusalPayload) -> Refusal:
        return cls(payload.kind, field=payload.field, text=payload.text)
