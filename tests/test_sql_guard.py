from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

EXECUTORS = {
    "execute",
    "executemany",
    "sql",
    "query",
    "from_query",
    "read_csv",
    "read_parquet",
    "read_json",
    "from_csv_auto",
    "table",
}
CONSTANT_NAME = re.compile(r"^_?[A-Z][A-Z0-9_]*$")
SAFE_BUILDERS = {"quote_ident", "quote_literal", "sample_clause"}

ALLOWED: dict[tuple[str, str], str] = {
    ("adperf/build.py", "run_build"): (
        "statements are the packaged .sql files, with relation names read from their own directives"
    ),
    ("adperf/commands.py", "query"): (
        "the query command runs the caller's SQL by design, on a read-only connection"
    ),
    ("adperf/engine/_answers.py", "revision"): (
        "fragments are constant text, every value is a bound parameter"
    ),
    ("adperf/engine/_ledger.py", "Snapshot._read_restatements"): (
        "built from a typed date, the EntityLevel literal and an int"
    ),
    ("adperf/engine/_ledger.py", "Snapshot.breakdowns"): ("built from a typed date"),
    ("adperf/engine/_ledger.py", "Snapshot.cells"): (
        "built from a typed date and the EntityLevel literal"
    ),
    ("adperf/engine/_ledger.py", "Snapshot.cut_stats"): (
        "built from a typed date and the MEASURES constant"
    ),
    ("adperf/engine/_ledger.py", "Snapshot.totals"): (
        "built from a typed date and the EntityLevel literal"
    ),
    ("adperf/engine/_ledger.py", "_fill_memo"): (
        "built from a typed date, the EntityLevel literal and the Metric enum"
    ),
    ("adperf/engine/_ledger.py", "append_estimates"): (
        "column names come from the estimate row builder, values are read from a frame"
    ),
    ("adperf/engine/_ledger.py", "current_estimates"): (
        "WHERE fragments are constants, every value is a bound parameter"
    ),
    ("adperf/engine/_ledger.py", "ensure_delivery_table"): (
        "column names and types come from module constants"
    ),
    ("adperf/engine/_ledger.py", "ensure_schema"): (
        "the stamp is a hex digest of module constants"
    ),
    ("adperf/engine/_ledger.py", "score_table"): (
        "built from a typed date and the EntityLevel literal"
    ),
    ("adperf/engine/_ledger.py", "scores"): ("built from a typed date and the EntityLevel literal"),
    ("adperf/ledger.py", "_copy_rows"): ("table names come from the MOVED_TABLES constant"),
    ("adperf/loading.py", "_count"): ("the table was validated by qualified() in the caller"),
    ("adperf/loading.py", "load_parquet"): (
        "the table is validated by qualified(), every other piece is quoted"
    ),
    ("adperf/sources/_files.py", "csv_to_parquet"): (
        "options are constant text, values and paths are quoted"
    ),
    ("adperf/sources/open_bandit.py", "OpenBandit._convert"): (
        "the column list is a constant and both paths are quoted"
    ),
    ("adperf/sources/upworthy.py", "packages_to_parquet"): ("column names and paths are quoted"),
    ("adperf/warehouse.py", "init_warehouse"): ("schema names come from the SCHEMAS constant"),
}


def _is_constant(node: ast.AST, assigned: dict[str, list[ast.AST]], depth: int = 0) -> bool:
    if depth > 8:
        return False
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.Name):
        if CONSTANT_NAME.match(node.id):
            return True
        values = assigned.get(node.id)
        return bool(values) and all(_is_constant(v, assigned, depth + 1) for v in values)
    if isinstance(node, ast.JoinedStr):
        return all(
            isinstance(v, ast.Constant)
            or (isinstance(v, ast.FormattedValue) and _is_constant(v.value, assigned, depth + 1))
            for v in node.values
        )
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _is_constant(node.left, assigned, depth + 1) and _is_constant(
            node.right, assigned, depth + 1
        )
    if isinstance(node, ast.Subscript):
        return isinstance(node.value, ast.Name) and bool(CONSTANT_NAME.match(node.value.id))
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Name):
            return func.id in SAFE_BUILDERS
        if isinstance(func, ast.Attribute) and func.attr in {"join", "format"}:
            return (
                isinstance(func.value, ast.Constant)
                and all(_is_constant(a, assigned, depth + 1) for a in node.args)
                and all(_is_constant(k.value, assigned, depth + 1) for k in node.keywords)
            )
        return False
    if isinstance(node, ast.GeneratorExp | ast.ListComp):
        return _is_constant(node.elt, assigned, depth + 1)
    return False


class _Scan(ast.NodeVisitor):
    def __init__(self, rel: str) -> None:
        self.rel = rel
        self.scope: list[str] = []
        self.assigned: list[dict[str, list[ast.AST]]] = [{}]
        self.found: list[tuple[str, str, int, str]] = []

    def _visit_scope(self, node: ast.AST, name: str) -> None:
        self.scope.append(name)
        local: dict[str, list[ast.AST]] = {}
        for child in ast.walk(node):
            if isinstance(child, ast.Assign):
                for t in child.targets:
                    if isinstance(t, ast.Name):
                        local.setdefault(t.id, []).append(child.value)
            elif isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name):
                if child.value is not None:
                    local.setdefault(child.target.id, []).append(child.value)
            elif isinstance(child, ast.AugAssign) and isinstance(child.target, ast.Name):
                local.setdefault(child.target.id, []).append(child.value)
        self.assigned.append(local)
        self.generic_visit(node)
        self.assigned.pop()
        self.scope.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_scope(node, node.name)

    visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        dynamic = (
            isinstance(func, ast.Attribute)
            and func.attr in EXECUTORS
            and node.args
            and not _is_constant(node.args[0], self.assigned[-1])
        )
        if dynamic:
            where = ".".join(self.scope) or "<module>"
            self.found.append((self.rel, where, node.lineno, ast.unparse(node.args[0])[:80]))
        self.generic_visit(node)


def unconstrained_sql_calls(root: Path) -> list[tuple[str, str, int, str]]:
    found: list[tuple[str, str, int, str]] = []
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        scan = _Scan(rel)
        scan.visit(ast.parse(path.read_text(encoding="utf-8")))
        found.extend(scan.found)
    return found


def test_sql_text_is_built_from_constants_only():
    offenders = [
        f"{rel}:{line} in {where}: {text}"
        for rel, where, line, text in unconstrained_sql_calls(SRC)
        if (rel, where) not in ALLOWED
    ]
    assert not offenders, (
        "SQL text built from a non-constant; bind values and allow-list identifiers:\n"
        + "\n".join(offenders)
    )


def test_allow_list_has_no_stale_entries():
    live = {(rel, where) for rel, where, _, _ in unconstrained_sql_calls(SRC)}
    assert sorted(set(ALLOWED) - live) == []


@pytest.mark.parametrize(
    "source",
    [
        "def f(con, x):\n    con.execute(f'SELECT {x}')",
        "def f(con, x):\n    con.execute('SELECT {}'.format(x))",
        "def f(con, x):\n    con.sql('SELECT ' + x)",
        "def f(con, x):\n    q = f'SELECT {x}'\n    con.execute(q)",
        "def f(con, x):\n    con.execute(x)",
    ],
)
def test_scanner_flags_dynamic_sql(tmp_path, source):
    (tmp_path / "m.py").write_text(source, encoding="utf-8")
    assert unconstrained_sql_calls(tmp_path)


@pytest.mark.parametrize(
    "source",
    [
        "def f(con, x):\n    con.execute('SELECT 1 WHERE a = ?', [x])",
        "Q = 'SELECT 1'\ndef f(con):\n    con.execute(Q + ' LIMIT 1')",
        "def f(con, x):\n    con.execute(f'SELECT {quote_ident(x)}')",
    ],
)
def test_scanner_passes_constant_sql(tmp_path, source):
    (tmp_path / "m.py").write_text(source, encoding="utf-8")
    assert not unconstrained_sql_calls(tmp_path)
