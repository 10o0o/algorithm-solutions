---
name: cp-postmortem
description: Write concise 10-line problem or contest postmortems, classify mistakes with the 5 failure codes, and update TRACKER.yaml Re-solve scheduling.
---

# CP Postmortem

Capture lean, actionable postmortems and keep [TRACKER.yaml](../../../TRACKER.yaml) synchronized without writing bloated essays.

## Guardrails

1. **10-Line Discipline:** Keep postmortems tight (~10-15 lines) following [templates/postmortem.md](../../../templates/postmortem.md) (problems) or [templates/contest-postmortem.md](../../../templates/contest-postmortem.md) (contests).
2. **5 Failure Codes:** Classify every mistake with one primary code from [AGENTS.md](../../../AGENTS.md):
   - `OBS` (missed observation)
   - `MOD` (wrong modeling / reduction)
   - `KNOW` (missing algorithm/DS; triggers topic study when `KNOW >= 2`)
   - `IMPL` (implementation bug / edge case)
   - `SPEED` (slow implementation / TLE)
3. **Facts Only:** Record only verified verdicts, actual time splits, and real counterexamples. Never guess unverified AC status, ratings, or contest history.

## Workflow

1. **Create or Update Note:**
   - **Problem postmortem:** Place `<slug>.md` beside `<slug>.py` or `<slug>.cpp` under `atcoder/`, `baekjoon/`, `codeforces/`, `cses/`, or `yosupo/`. Set `solution` in YAML frontmatter to the exact sibling filename.
   - **Contest postmortem:** Place `<slug>.md` under `contests/` using [templates/contest-postmortem.md](../../../templates/contest-postmortem.md).
2. **Update `TRACKER.yaml` via CLI:**
   - Enqueue a failed, upsolved, or override problem (`d3`, due `+3d`):
     ```bash
     uv run --frozen python scripts/tracker.py enqueue <problem> --code <OBS|MOD|KNOW|IMPL|SPEED> --topic <topic> --note "<1-line takeaway>"
     ```
   - Record a Re-solve attempt (`d3 -> d14 -> graduated` or reset to `d3`):
     ```bash
     uv run --frozen python scripts/tracker.py pass <problem>
     uv run --frozen python scripts/tracker.py fail <problem>
     ```
3. **Validate:** Run both validators before finishing:
   ```bash
   uv run --frozen python scripts/validate_notes.py
   uv run --frozen python scripts/tracker.py validate
   ```
