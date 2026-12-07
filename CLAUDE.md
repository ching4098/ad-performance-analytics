## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- The graph is built locally and is not committed. Start work with `scripts/start-work.ps1 <name>` (or `.sh`), which creates a worktree from origin/main and builds its graph. If graphify-out/graph.json is missing, run `graphify update .` first.
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- Never commit anything under graphify-out/. It is git-ignored.

## No comments in code

Code under `src/`, `tests/` and `scripts/` carries no comments and no docstrings. `tests/test_no_comments.py` enforces it and runs in CI.

Rules:
- Do not write a comment or docstring to explain, justify or warn. The only allowed forms are bare tool directives (`# type: ignore[code]`, `# noqa: CODE`, nothing after them), script command docstrings (they are `--help` text), and the `-- requires:` / `-- requires_any:` header lines in SQL files.
- A rule the code must keep goes into a name, a type, an assert or a test, never a note to the next agent.
- If a fix needs a justification to look acceptable, it is the wrong fix: fix the cause instead.
- Reasons, method choices and data facts go in `docs/` (findings, design, `docs/data-sources.md`). `docs/` tracks the research and is free text.
- Never loosen `tests/test_no_comments.py` to let a comment through.
