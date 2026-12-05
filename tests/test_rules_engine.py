from __future__ import annotations

import ast
from pathlib import Path

from adperf import engine

ENGINE_DIR = Path(__file__).resolve().parents[1] / "src" / "adperf" / "engine"


def _step_codes_in_engine_source() -> set[str]:
    codes = set()
    for path in ENGINE_DIR.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "Step"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                codes.add(node.args[0].value)
    return codes


def test_every_step_an_analysis_can_log_has_a_sentence_in_explain():
    codes = _step_codes_in_engine_source()
    assert codes, "no Step(...) calls found; the scan no longer sees the analyses"
    assert codes - set(engine.say.STEP_TEMPLATES) == set()


def test_every_flag_has_a_sentence_in_explain():
    assert set(engine.Flag) - set(engine.say.FLAG_TEMPLATES) == set()
