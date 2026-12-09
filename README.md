# algorithm-solutions (`10o0o`)

High-rank competitive programming training workspace targeting **AtCoder Orange/Red** and **Codeforces Red**, built around **Python (PyPy3)** as the primary language with an optional **C++20** escalation track.

## Core Documents

- [AGENTS.md](AGENTS.md) — Balanced Sparring coaching rules, verification commands, and workflow guardrails
- [CURRICULUM.md](CURRICULUM.md) — Phase 1–4 roadmap, 10–15h/week routine, resource map, and `OBS/MOD/KNOW/IMPL/SPEED` failure codes
- [TRACKER.yaml](TRACKER.yaml) — Live handles, ratings, phase, D+3/D+14 Re-solve queue, and mistake log

## Quickstart Commands

```bash
# Sync dependencies in single root .venv
uv sync --frozen

# Fast Check (tests + note validation)
uv run --frozen python -m unittest discover -s tests -v
uv run --frozen python scripts/validate_notes.py

# Start Competitive Companion router (Python default, or C++20)
make route
make route ROUTE_LANG=cpp

# Run a solution (auto-detects .py / .cpp; SAN=1 enables ASan+UBSan for C++)
make run FILE=templates/python.py
make run FILE=templates/cpp20.cpp SAN=1

# Full Check
make check
```

## Directory Layout

| Path | Purpose |
| --- | --- |
| [atcoder/](atcoder/), [baekjoon/](baekjoon/), [codeforces/](codeforces/), [cses/](cses/), [yosupo/](yosupo/) | Active CP solutions (`.py` / `.cpp`) and concise postmortems (`.md`) |
| [contests/](contests/) | Virtual and live contest retrospectives (e.g., [contests/abc482.md](contests/abc482.md)) |
| [knowledge/](knowledge/) | Focused algorithm and data-structure reference notes |
| [lib/](lib/) | PyPy3-optimized starter library (`lib/py/`) and C++20 slot (`lib/cpp/`) |
| [templates/](templates/) | Solution, stress-test generator, and postmortem templates |
| [scripts/](scripts/) | Companion router, note validator, and training CLI utilities |
| [tests/](tests/) | Automated unit tests for workspace scripts and libraries |
| [archive/leetcode/](archive/leetcode/) | Archived LeetCode solutions and notes |
