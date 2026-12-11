from __future__ import annotations

from datetime import date

import pytest

from adperf.contract.types import Code, Envelope, RefusalPayload
from adperf.errors import RULES, STEPS, Refusal, family


@pytest.mark.parametrize("code", list(Code))
def test_every_code_has_a_rule_with_a_template_and_a_step(code: Code):
    rule = RULES[code]
    assert rule.template and rule.step in STEPS
    assert rule.status != 500 and 400 <= rule.status < 600
    assert rule.exit in (1, 2)


def test_the_rules_table_has_no_row_without_a_code():
    assert set(RULES) == set(Code)


@pytest.mark.parametrize("code", list(Code))
def test_no_template_names_a_flag(code: Code):
    assert "--" not in RULES[code].template


def test_a_refusal_is_a_value_error_that_says_what_to_do():
    refusal = Refusal(Code.bad_day, "as_of is not a day.", field="as_of")
    assert isinstance(refusal, ValueError)
    assert str(refusal) == "as_of is not a day. Use a day written like 2026-03-02."
    assert refusal.say.code == "input.bad_day" and refusal.field == "as_of"
    assert (refusal.status, refusal.exit) == (400, 2)


def test_environment_codes_use_the_env_family():
    assert family(Code.ledger_locked) == "env" and family(Code.config_invalid) == "env"
    assert family(Code.empty_file) == "input"
    assert Refusal(Code.ledger_locked).say.code == "env.ledger_locked"


def test_a_refusal_survives_the_wire():
    refusal = Refusal(Code.binary_file, "a.csv is binary.", field="upload")
    payload = refusal.payload()
    wire = Envelope[RefusalPayload](
        contract="1.12.0", command="uploads", as_of=date(2026, 12, 1), data=payload
    ).model_dump_json()
    back = Envelope[RefusalPayload].model_validate_json(wire).data
    rebuilt = Refusal.from_payload(back)
    assert (rebuilt.code, rebuilt.field, str(rebuilt)) == (refusal.code, "upload", str(refusal))
    assert rebuilt.next_steps == refusal.next_steps
