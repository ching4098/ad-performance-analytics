from __future__ import annotations

import ast
from pathlib import Path

from adperf.inputs import models, types

SRC = Path(__file__).resolve().parents[1] / "src" / "adperf"
COMMANDS = SRC / "commands.py"
BACKEND = SRC / "backend.py"
ROUTES = SRC / "service" / "routes.py"
RESEARCH_COMMANDS = frozenset({"fetch", "load", "query", "analyze_ctr", "analyze_uplift"})
CONVERTED = frozenset({"int", "float", "datetime", "date"})
PARSERS = frozenset({"fromisoformat", "strptime"})
NUMBER_CASTS = frozenset({"int", "float"})
BACKEND_PLAIN = frozenset({"Path", "Verdict", "None"})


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


def _called(node: ast.AST) -> set[str]:
    found: set[str] = set()
    for call in ast.walk(node):
        if isinstance(call, ast.Call):
            func = call.func
            if isinstance(func, ast.Name):
                found.add(func.id)
            elif isinstance(func, ast.Attribute):
                found.add(func.attr)
    return found


def _reaches(name: str, functions: dict[str, ast.FunctionDef], target: str) -> bool:
    seen: set[str] = set()
    todo = [name]
    while todo:
        current = todo.pop()
        if current in seen or current not in functions:
            continue
        seen.add(current)
        called = _called(functions[current])
        if target in called:
            return True
        todo.extend(called)
    return False


def test_no_script_command_lets_typer_convert_a_value_that_adperf_inputs_owns() -> None:
    functions = _functions(_tree(COMMANDS))
    bad = [
        f"{name}({arg.arg}: {ast.unparse(arg.annotation)})"
        for name, node in functions.items()
        if _is_command(node) and name not in RESEARCH_COMMANDS
        for arg in node.args.args
        if _names(arg.annotation) & CONVERTED
    ]
    assert not bad, (
        "take these options as text and parse them with a model from adperf.inputs.models "
        f"(for example AsOfIn, ShowIn, LimitIn): {bad}"
    )


def test_every_script_command_that_reaches_the_backend_parses_its_values_first() -> None:
    functions = _functions(_tree(COMMANDS))
    unparsed = [
        name
        for name, node in functions.items()
        if _is_command(node)
        and _reaches(name, functions, "choose")
        and not _reaches(name, functions, "_parsed")
    ]
    assert not unparsed, (
        f"parse the options with a model from adperf.inputs.models through _parsed: {unparsed}"
    )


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
        called = _called(_tree(path))
        found += [f"{path.name}: {name}()" for name in sorted(called & PARSERS)]
        if path != BACKEND:
            found += [f"{path.name}: {name}()" for name in sorted(called & NUMBER_CASTS)]
    assert not found, f"parse request values with adperf.inputs instead: {found}"
