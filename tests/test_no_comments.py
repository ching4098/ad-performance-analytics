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
APP_DIRS = (
    "app/src",
    "app/src-tauri/src",
    "app/crates/adperf-client/src",
    "app/crates/adperf-client/tests",
    "app/crates/adperf-tui/src",
    "app/crates/adperf-tui/tests",
    "app/crates/adperf-tui/examples",
    "app/crates/gen-contract/src",
    "app/scripts",
    "scripts/demo",
)
APP_SUFFIXES = (".ts", ".tsx", ".mjs", ".rs", ".css")
TS_DIRECTIVE = re.compile(r"// @ts-expect-error: \S.*")
RAW_STRING = re.compile(r'b?r(#*)"')
CHAR_LITERAL = re.compile(r"'(?:\\u\{[0-9a-fA-F]+\}|\\.|[^\\'\n])'")
REQUIRES = re.compile(r"\s*#requires\b", re.IGNORECASE)
LINE_STRING = re.compile(r"'(?:[^'\\\n]|\\.)*'")


def shell_comments(text: str, powershell: bool) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    block_open = False
    for number, line in enumerate(text.splitlines(), 1):
        if number == 1 and line.startswith("#!"):
            continue
        quote = ""
        i = 0
        if powershell and REQUIRES.match(line):
            continue
        while i < len(line):
            ch = line[i]
            if block_open:
                end = line.find("#>", i)
                found.append((number, line[i:]))
                block_open = end == -1
                i = len(line) if end == -1 else end + 2
                continue
            if quote:
                if ch == ("`" if powershell else "\\") and quote == '"':
                    i += 1
                elif ch == quote:
                    quote = ""
            elif ch in "\"'":
                quote = ch
            elif powershell and line.startswith("<#", i):
                block_open = True
                continue
            elif ch == "#" and (i == 0 or line[i - 1].isspace() or line[i - 1] in ";}"):
                found.append((number, line[i:]))
                break
            i += 1
    return found


def _python_files() -> list[Path]:
    return sorted(
        p
        for d in ("src", "tests", "scripts")
        for p in (ROOT / d).rglob("*.py")
        if "__pycache__" not in p.parts
    )


def _is_script_command(node: ast.AST) -> bool:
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
        if documented and not _is_script_command(node):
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


def c_style_comments(text: str, suffix: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    rust, css = suffix == ".rs", suffix == ".css"
    i, line, n = 0, 1, len(text)
    while i < n:
        ch, two = text[i], text[i : i + 2]
        if ch == "\n":
            line += 1
            i += 1
        elif two == "//" and not css:
            end = text.find("\n", i)
            end = n if end == -1 else end
            found.append((line, text[i:end]))
            i = end
        elif two == "/*":
            end = text.find("*/", i + 2)
            end = n if end == -1 else end + 2
            found.append((line, text[i:end]))
            line += text.count("\n", i, end)
            i = end
        elif rust and (raw := RAW_STRING.match(text, i)):
            closing = '"' + raw.group(1)
            end = text.find(closing, raw.end())
            end = n if end == -1 else end + len(closing)
            line += text.count("\n", i, end)
            i = end
        elif ch == '"' or (ch == "`" and not rust):
            j = i + 1
            while j < n and text[j] != ch:
                j += 2 if text[j] == "\\" else 1
            end = min(j + 1, n)
            line += text.count("\n", i, end)
            i = end
        elif ch == "'":
            literal = (CHAR_LITERAL if rust else LINE_STRING).match(text, i)
            i = literal.end() if literal else i + 1
        else:
            i += 1
    return found


def app_violations(path: Path) -> list[str]:
    where = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8")
    return [
        f"{where}:{line}: comment {comment[:60]!r}"
        for line, comment in c_style_comments(text, path.suffix)
        if not TS_DIRECTIVE.fullmatch(comment)
    ]


def _app_files() -> list[Path]:
    return sorted(
        p
        for d in APP_DIRS
        for p in (ROOT / d).rglob("*")
        if p.is_file() and p.suffix in APP_SUFFIXES
    )


def test_code_carries_no_comments():
    found = [v for p in _python_files() for v in violations(p)] + other_violations()
    assert not found, "\n".join(found)


def test_app_code_carries_no_comments():
    files = _app_files()
    assert {p.suffix for p in files} >= {".rs", ".ts", ".tsx", ".css"}
    found = [v for p in files for v in app_violations(p)]
    assert not found, "\n".join(found)


def test_shell_scripts_carry_no_comments():
    scripts = sorted([*(ROOT / "scripts").glob("*.sh"), *(ROOT / "scripts").glob("*.ps1")])
    assert {p.suffix for p in scripts} >= {".sh", ".ps1"}
    found = [
        f"{p.relative_to(ROOT).as_posix()}:{line}: comment {comment[:60]!r}"
        for p in scripts
        for line, comment in shell_comments(p.read_text(encoding="utf-8"), p.suffix == ".ps1")
    ]
    assert not found, "\n".join(found)


def test_shell_scanner_finds_comments_and_skips_strings():
    sh = (
        "#!/usr/bin/env sh\n"
        + "echo \"a # b\" '#' $#\n"
        + "ls # note\n# whole\n"
        + 'echo "x\\" # y"\n'
    )
    assert [line for line, _ in shell_comments(sh, False)] == [3, 4]
    sh_tight = "x=1;# c\na#b\necho ${x#pre}\n"
    assert [line for line, _ in shell_comments(sh_tight, False)] == [1]
    ps = 'Write-Host "a `" # b"\n<# block\nmore #>\n$x = 1 # tail\n'
    assert [line for line, _ in shell_comments(ps, True)] == [2, 3, 4]
    requires = "#requires -Version 5\n  #REQUIRES -Modules x\n"
    assert shell_comments(requires, True) == []
    ps_tight = "$x=1;# c\n@{a=1}#c\n$y = $a#b\n"
    assert [line for line, _ in shell_comments(ps_tight, True)] == [1, 2]


def test_scanner_finds_comments_and_skips_strings():
    rust = (
        'let a = "http://x"; // note\n'
        'let b = r#"/* not */"#;\n'
        "fn f<'a>(x: &'a str) {}\n"
        "let c = '\"'; /// doc\n"
        "/* block\nmore */\n"
        "let d = 1;\n"
    )
    assert [line for line, _ in c_style_comments(rust, ".rs")] == [1, 4, 5]
    ts = "const u = \"http://x\"; const t = `a // b`; const q = '//';\nconst n = 1; // trailing\n"
    assert [line for line, _ in c_style_comments(ts, ".ts")] == [2]
    assert c_style_comments("a { color: red; } /* c */", ".css") == [(1, "/* c */")]
    assert c_style_comments("// @ts-expect-error: why\n", ".ts") == [
        (1, "// @ts-expect-error: why")
    ]
