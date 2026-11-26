from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTIVE = re.compile(
    r"# (type: ignore\[[a-z-]+(, [a-z-]+)*\]|noqa: [A-Z]+[0-9]+(, [A-Z]+[0-9]+)*)"
)
SQL_DIRECTIVE = re.compile(r"-- requires(_any)?: \S.*")
SQL_IN_STRING = re.compile(r"(?:\n[ \t]*| )-- ")


def _python_files() -> list[Path]:
    return sorted(
        p
        for d in ("src", "tests", "scripts")
        for p in (ROOT / d).rglob("*.py")
        if "__pycache__" not in p.parts
    )


def _is_cli_command(node: ast.AST) -> bool:
    return isinstance(node, ast.FunctionDef) and any(
        isinstance(d, ast.Call)
        and isinstance(d.func, ast.Attribute)
        and d.func.attr in ("command", "callback")
        for d in node.decorator_list
    )


def violations(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    where = path.relative_to(ROOT).as_posix()
    found = []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT and not DIRECTIVE.fullmatch(tok.string):
            found.append(f"{where}:{tok.start[0]}: comment {tok.string[:60]!r}")
    kinds = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    for node in ast.walk(ast.parse(text)):
        documented = isinstance(node, kinds) and ast.get_docstring(node) is not None
        is_text = isinstance(node, ast.Constant) and isinstance(node.value, str)
        if is_text and SQL_IN_STRING.search(node.value):
            found.append(f"{where}:{node.lineno}: SQL comment in a string")
        if documented and not _is_cli_command(node):
            line = getattr(node, "lineno", 1)
            found.append(f"{where}:{line}: docstring on {getattr(node, 'name', 'module')}")
    return found


def other_violations() -> list[str]:
    found = []
    for p in sorted((ROOT / "src").rglob("*.sql")):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if "--" in line and not SQL_DIRECTIVE.fullmatch(line.strip()):
                found.append(f"{p.relative_to(ROOT).as_posix()}:{i}: comment {line[:60]!r}")
    for p in sorted((ROOT / "src").rglob("*.yaml")):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("#"):
                found.append(f"{p.relative_to(ROOT).as_posix()}:{i}: comment {line[:60]!r}")
    return found


def test_code_carries_no_comments():
    found = [v for p in _python_files() for v in violations(p)] + other_violations()
    assert not found, "\n".join(found)
