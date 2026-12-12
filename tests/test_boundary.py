from __future__ import annotations

import ast
from pathlib import Path
from typing import NewType

from adperf.inputs import models, types

SRC = Path(__file__).resolve().parents[1] / "src" / "adperf"
COMMANDS = SRC / "commands.py"
BACKEND = SRC / "backend.py"
ROUTES = SRC / "service" / "routes.py"
RESEARCH_COMMANDS = frozenset({"fetch", "load", "query", "analyze_ctr", "analyze_uplift"})
CONVERTED = frozenset({"int", "float", "datetime", "date"})
UNPARSED_KINDS = frozenset({"bool", "Path"})
PARSE_CALLS = frozenset({"_parsed", "_accepted_codes"})
DAY_PARSERS = frozenset({"fromisoformat", "strptime"})
NUMBER_CASTS = frozenset({"int", "float"})
BACKEND_PLAIN = frozenset({"Path", "Verdict", "None"})
BACKEND_MODULE = "adperf.backend"
INPUT_TYPES = frozenset(name for name, value in vars(types).items() if isinstance(value, NewType))


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}


def _is_command(node: ast.FunctionDef) -> bool:
    return any(
        isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "command"
        for d in node.decorator_list
    )


def _names(node: ast.AST | None) -> set[str]:
    if node is None:
        return set()
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)
    }


def _calls(node: ast.AST) -> list[ast.Call]:
    return [call for call in ast.walk(node) if isinstance(call, ast.Call)]


def _call_name(call: ast.Call) -> str:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return ""


def _imports_backend(node: ast.AST) -> set[str]:
    bound: set[str] = set()
    for item in ast.walk(node):
        if isinstance(item, ast.Import):
            bound |= {
                (alias.asname or alias.name).split(".")[0]
                for alias in item.names
                if alias.name == BACKEND_MODULE
            }
        elif isinstance(item, ast.ImportFrom) and item.module == BACKEND_MODULE:
            bound |= {alias.asname or alias.name for alias in item.names}
        elif isinstance(item, ast.ImportFrom) and item.module == "adperf":
            bound |= {alias.asname or alias.name for alias in item.names if alias.name == "backend"}
    return bound


def _backend_names(tree: ast.Module) -> set[str]:
    names = {"backend"} | {
        name
        for node in tree.body
        if not isinstance(node, ast.FunctionDef)
        for name in _imports_backend(node)
    }
    assigns = [node for node in tree.body if isinstance(node, ast.Assign | ast.AnnAssign)]
    grown = True
    while grown:
        grown = False
        for node in assigns:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            bound = {t.id for t in targets if isinstance(t, ast.Name)}
            if not bound <= names and _names(node.value) & names:
                names |= bound
                grown = True
    return names


def _reaches_backend(
    name: str, functions: dict[str, ast.FunctionDef], backend_names: set[str]
) -> bool:
    seen: set[str] = set()
    todo = [name]
    while todo:
        current = todo.pop()
        if current in seen or current not in functions:
            continue
        seen.add(current)
        body = functions[current]
        used = {n.id for n in ast.walk(body) if isinstance(n, ast.Name)}
        if used & backend_names or _imports_backend(body):
            return True
        todo.extend(_call_name(call) for call in _calls(body))
    return False


def _passes(call: ast.Call, value: str) -> list[int | str]:
    where: list[int | str] = [
        i for i, arg in enumerate(call.args) if isinstance(arg, ast.Name) and arg.id == value
    ]
    where += [
        k.arg
        for k in call.keywords
        if k.arg and isinstance(k.value, ast.Name) and k.value.id == value
    ]
    return where


def _is_parsed(
    function: str,
    value: str,
    functions: dict[str, ast.FunctionDef],
    seen: set[tuple[str, str]],
) -> bool:
    if (function, value) in seen:
        return False
    seen.add((function, value))
    for call in _calls(functions[function]):
        name = _call_name(call)
        places = _passes(call, value)
        if not places:
            continue
        if name in PARSE_CALLS:
            return True
        if isinstance(call.func, ast.Name) and name in functions:
            params = [a.arg for a in functions[name].args.args]
            for place in places:
                target = params[place] if isinstance(place, int) else place
                if _is_parsed(name, target, functions, seen):
                    return True
    return False


def command_problems(source: str, research: frozenset[str] = RESEARCH_COMMANDS) -> list[str]:
    tree = ast.parse(source)
    functions = _functions(tree)
    backend_names = _backend_names(tree)
    problems: list[str] = []
    for name, node in functions.items():
        if not _is_command(node):
            continue
        reaches = _reaches_backend(name, functions, backend_names)
        if name in research:
            if reaches:
                problems.append(f"{name} is on the research list but reaches the backend")
            continue
        for arg in node.args.args:
            kinds = _names(arg.annotation)
            if kinds & CONVERTED:
                problems.append(f"{name}({arg.arg}) is converted by typer, not adperf.inputs")
            elif (
                reaches
                and not kinds <= UNPARSED_KINDS | {"None"}
                and not _is_parsed(name, arg.arg, functions, set())
            ):
                problems.append(f"{name}({arg.arg}) reaches the backend without _parsed")
    problems += [
        f"{_call_name(call)}() wraps a raw value at line {call.lineno}"
        for call in _calls(tree)
        if _call_name(call) in INPUT_TYPES
    ]
    return problems


def test_every_script_command_parses_each_option_it_sends_to_the_backend() -> None:
    problems = command_problems(COMMANDS.read_text(encoding="utf-8"))
    assert not problems, (
        f"parse each option with a model from adperf.inputs.models through _parsed: {problems}"
    )


PARSED = """
@app.command("explain")
def explain_cmd(estimate_id: str, as_json: bool = JsonOpt) -> None:
    params = _parsed(RouteIdParams, id=estimate_id)
    backend.choose().explain(params.id)


@app.command("approve")
def approve(recommendation_id: str, note: str | None = None) -> None:
    _decide(recommendation_id, "approved", note)


def _decide(recommendation_id: str, verdict: str, note: str | None) -> None:
    body = _parsed(DecisionRequest, id=recommendation_id, verdict=verdict, note=note)
    backend.choose().decide(body.id, body.verdict, body.note)
"""
ALIASED = """
@app.command("explain")
def explain_cmd(estimate_id: str) -> None:
    pick = backend.choose
    pick().explain(estimate_id)
"""
WRAPPED = """
@app.command("explain")
def explain_cmd(estimate_id: str, as_of: str | None = None) -> None:
    _parsed(AsOfParams, as_of=as_of)
    backend.choose().explain(RouteId(estimate_id))
"""
TYPED = """
@app.command("brief")
def brief_cmd(limit: int = 5) -> None:
    params = _parsed(RecommendationsParams)
    backend.choose().brief(None, params.limit)
"""
MODULE_ALIAS = """
_pick = backend.choose


@app.command("explain")
def explain_cmd(estimate_id: str) -> None:
    _pick().explain(estimate_id)
"""
LOCAL_IMPORT = """
@app.command("explain")
def explain_cmd(estimate_id: str) -> None:
    from adperf.backend import choose

    choose().explain(estimate_id)
"""
HELPER_SKIPS_THE_PARSE = """
@app.command("approve")
def approve(recommendation_id: str, note: str | None = None) -> None:
    _decide(recommendation_id, note)


def _decide(recommendation_id: str, note: str | None) -> None:
    body = _parsed(DecisionRequest, id=recommendation_id)
    backend.choose().decide(body.id, "approved", note)
"""


def test_the_lint_passes_a_command_that_parses_every_option_itself_or_in_a_helper() -> None:
    assert command_problems(PARSED) == []


def test_the_lint_flags_a_backend_reached_through_an_alias() -> None:
    assert command_problems(ALIASED) == [
        "explain_cmd(estimate_id) reaches the backend without _parsed"
    ]


def test_the_lint_flags_a_backend_reached_through_a_module_level_alias() -> None:
    assert command_problems(MODULE_ALIAS) == [
        "explain_cmd(estimate_id) reaches the backend without _parsed"
    ]


def test_the_lint_flags_a_backend_imported_inside_a_command() -> None:
    assert command_problems(LOCAL_IMPORT) == [
        "explain_cmd(estimate_id) reaches the backend without _parsed"
    ]


def test_the_lint_flags_an_unrelated_parse_and_a_raw_value_wrapped_in_an_input_type() -> None:
    problems = command_problems(WRAPPED)
    assert "explain_cmd(estimate_id) reaches the backend without _parsed" in problems
    assert any(p.startswith("RouteId() wraps a raw value") for p in problems)


def test_the_lint_flags_an_option_typer_converts() -> None:
    problems = command_problems(TYPED)
    assert "brief_cmd(limit) is converted by typer, not adperf.inputs" in problems


def test_the_lint_follows_an_option_into_a_helper() -> None:
    assert command_problems(HELPER_SKIPS_THE_PARSE) == [
        "approve(note) reaches the backend without _parsed"
    ]


def test_the_lint_flags_a_real_command_moved_onto_the_research_list() -> None:
    source = COMMANDS.read_text(encoding="utf-8")
    assert command_problems(source, RESEARCH_COMMANDS | {"brief_cmd"}) == [
        "brief_cmd is on the research list but reaches the backend"
    ]


def test_the_backend_takes_only_parsed_values() -> None:
    owned = {
        name
        for module in (types, models)
        for name, value in vars(module).items()
        if getattr(value, "__module__", None) == module.__name__
    }
    protocol = next(
        node
        for node in _tree(BACKEND).body
        if isinstance(node, ast.ClassDef) and node.name == "Backend"
    )
    raw = [
        f"{method.name}({arg.arg}: {ast.unparse(arg.annotation)})"
        for method in protocol.body
        if isinstance(method, ast.FunctionDef)
        for arg in method.args.args + method.args.kwonlyargs
        if arg.annotation is not None and _names(arg.annotation) - owned - BACKEND_PLAIN
    ]
    assert not raw, f"type these Backend parameters with a type from adperf.inputs: {raw}"


def test_the_boundary_modules_never_parse_a_day_or_a_number_by_hand() -> None:
    found: list[str] = []
    for path in (COMMANDS, BACKEND, ROUTES):
        called = {_call_name(call) for call in _calls(_tree(path))}
        found += [f"{path.name}: {name}()" for name in sorted(called & DAY_PARSERS)]
        if path != BACKEND:
            found += [f"{path.name}: {name}()" for name in sorted(called & NUMBER_CASTS)]
    assert not found, f"parse request values with adperf.inputs instead: {found}"
