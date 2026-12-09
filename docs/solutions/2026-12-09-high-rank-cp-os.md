# Compound Learnings — ralph/high-rank-cp-os

- **Date:** 2026-12-09
- **Branch:** `ralph/high-rank-cp-os`

## Codebase Patterns
- `scripts/validate_notes.py`: `PLATFORM_DIRECTORIES` = `{atcoder, baekjoon, codeforces, cses, yosupo}`, `ALLOWED_SOLUTION_SUFFIXES` = `{.py, .cpp}`, `EXCLUDED_DIRECTORIES` = `{archive}` (excluded from discovery, still linkable from `knowledge/`).
- Worktree `.git` index writes require unsandboxed git commands; keep file edits and test runs inside the sandbox.

## Story Learnings
- **US-001**: Moving `leetcode/` to `archive/leetcode/` required updating relative links in 6 `knowledge/` notes, and keeping `archive` out of `PROHIBITED_COMPONENTS` allows those historical links to validate cleanly.
- **US-002**: Only create markdown relative links to files that already exist; reference future CLI/Makefile targets as inline code until their stories land.
- **US-003**: PyYAML `safe_load` parses unquoted `YYYY-MM-DD` as `datetime.date`; strict string validation rejects unquoted dates while `safe_dump` preserves quoted ISO date strings.
- **US-004**: Reusing `scripts.tracker` helpers from a directly executed script under `scripts/` requires ensuring `REPO_ROOT` is on `sys.path` when `__package__` is empty; run `ruff check` alongside `py_compile` for clean Python 3.12 lint hygiene.
- **US-005**: When generating `.cpp` files in `companion_router.py`, skip the Python `# -*- coding: utf-8 -*-` header and match both `#` and `//` URL comments in `source_identity`; keep `.cpp` and `.py` filename scans scoped to the active extension so dual solutions coexist cleanly.
- **US-006**: Keep `Generic[T]` (`# noqa: UP046`) instead of PEP 695 `class Foo[T]:` in `lib/py/` so templates remain copy-paste compatible with AtCoder/Codeforces PyPy3 (Python 3.10) while passing Python 3.12 `ruff check`.
- **US-007**: All 4 skills stay well under 80 lines and validate relative links, repo-path CLI references, YAML frontmatter, and Balanced Sparring/counterexample-first guardrails automatically.
- **US-008**: Compiling C++ `make run` outputs into `.local/run.out` keeps the workspace clean under `.gitignore` without polluting problem directories.

## Evaluator Findings
- **[Minor][quality] `tests/fixtures/checkpoint_scenarios.json`** — Orphan fixture: its only consumer, tests/test_checkpoint_contract.py, was deleted in US-001, and no remaining test uses it. -> Delete tests/fixtures/checkpoint_scenarios.json together with the legacy test.
- **[Minor][spec] `scripts/ralph/prd.json (all stories: 'Typecheck passes')`** — No type checker (mypy/pyright) is configured, so 'Typecheck passes' can only be checked through py_compile in make check. -> Either define the type check command explicitly or reword the criterion as a py_compile syntax check.

## AGENTS.md Promotion Candidates
- [ ] `scripts/validate_notes.py`: `PLATFORM_DIRECTORIES` = `{atcoder, baekjoon, codeforces, cses, yosupo}`, `ALLOWED_SOLUTION_SUFFIXES` = `{.py, .cpp}`, `EXCLUDED_DIRECTORIES` = `{archive}` (excluded from discovery, still linkable from `knowledge/`).
- [ ] Worktree `.git` index writes require unsandboxed git commands; keep file edits and test runs inside the sandbox.
