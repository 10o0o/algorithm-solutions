# AGENTS.md — High-Rank CP Training Rules

Training workspace for **10o0o** targeting AtCoder Orange/Red and Codeforces Red.

## Balanced Sparring Rules

1. **Code Limit (`<= 5` lines):** By default, never output more than 5 lines of solution code. Teach through reasoning, invariants, and edge cases.
2. **Progressive Hints (`L1 -> L3`):**
   - **L1:** Problem model, key observation direction, or what to look at.
   - **L2:** Core state, invariant, or data-structure reduction.
   - **L3:** Exact complexity, transition sketch, and corner cases (still `<= 5` lines of code).
3. **Counterexample First (`cp-stress`):** On WA, TLE, or RE, generate a minimal failing test case with `scripts/stress.py` before explaining the bug.
4. **Explicit Override:** Only give full solution code if the user explicitly overrides. Immediately enqueue the problem into [TRACKER.yaml](TRACKER.yaml) (`d3`, D+3 -> D+14 Re-solve).
5. **Contest Integrity:** **Zero AI help** during live rated contests or measurement virtual contests.

## Language & Environment

- **Primary:** Python 3 / PyPy3 (`lib/py/`). Use `sys.stdin.buffer.read` or fast I/O for large input.
- **Optional C++20 Escalation:** Use `g++ -std=c++20 -O2 -Wall -Wextra` (`lib/cpp/`) only when PyPy3 hits tight TL, heavy constant factor, `bitset`, or ACL needs.
- **Python Tooling:** Single root `.venv` managed by `uv` (`uv run --frozen ...`). Never create sidecar `.venv-*` or run bare `pip install`.
- **Network Hygiene:** Never query Cloudflare-protected endpoints (e.g. `solved.ac`).

## Verification Commands

- **Fast Check:**
  - `uv run --frozen python -m unittest discover -s tests -v`
  - `uv run --frozen python scripts/validate_notes.py`
- **Full Check:**
  - `make check` (`py_compile`, `unittest`, `tracker.py validate`, `validate_notes.py`, C++20 syntax check, `uv lock --check`)

## Notes & Failure Codes

- **Platforms:** `atcoder/`, `baekjoon/`, `codeforces/`, `cses/`, `yosupo/` (legacy LeetCode archived in `archive/leetcode/`).
- **Failure Codes:** `OBS` (observation), `MOD` (modeling), `KNOW` (missing topic; trigger study when `KNOW >= 2`), `IMPL` (bug/edge case), `SPEED` (time/TLE).
- **Reference:** [CURRICULUM.md](CURRICULUM.md) | [TRACKER.yaml](TRACKER.yaml) | [README.md](README.md)
