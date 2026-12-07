from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"\bC[L]I\b")
SCANNED = (
    "src",
    "tests",
    "scripts",
    "docker",
    "docs",
    "app/crates",
    "app/src",
    "app/src-tauri/src",
    "README.md",
    "CLAUDE.md",
    "CONTRIBUTING.md",
)
SKIPPED = ("docs/findings/", "tests/test_no_cli_word.py")
SUFFIXES = {
    ".py",
    ".rs",
    ".ts",
    ".tsx",
    ".md",
    ".html",
    ".toml",
    ".yaml",
    ".yml",
    ".sh",
    ".ps1",
    ".sql",
}
THIRD_PARTY = {
    "README.md": ("Google Cloud CLI",),
}


def files() -> list[Path]:
    found: list[Path] = []
    for entry in SCANNED:
        base = ROOT / entry
        paths = [base] if base.is_file() else sorted(base.rglob("*"))
        found += [p for p in paths if p.is_file() and p.suffix in SUFFIXES]
    return [p for p in found if not p.relative_to(ROOT).as_posix().startswith(SKIPPED)]


def mentions(path: Path) -> list[str]:
    where = path.relative_to(ROOT).as_posix()
    allowed = THIRD_PARTY.get(where, ())
    found = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        for name in allowed:
            line = line.replace(name, "")
        if WORD.search(line):
            found.append(f"{where}:{number}: {line.strip()[:80]}")
    return found


def test_the_old_command_line_name_is_not_used():
    found = [hit for path in files() for hit in mentions(path)]
    assert not found, (
        "say 'script command' for a command a program runs, or 'terminal interface' for the "
        "screen; add a third-party name to THIRD_PARTY only when it is not ours:\n"
        + "\n".join(found)
    )


def test_the_allowlist_names_only_things_that_are_still_there():
    for where, names in THIRD_PARTY.items():
        text = (ROOT / where).read_text(encoding="utf-8")
        for name in names:
            assert name in text, f"{where} no longer mentions {name}; remove it from THIRD_PARTY"
