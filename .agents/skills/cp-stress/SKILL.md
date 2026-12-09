---
name: cp-stress
description: Counterexample-first debugging skill for WA, TLE, or RE using scripts/stress.py to capture minimal failing test cases without spoiling the bug fix.
---

# CP Stress (Counterexample First)

Isolate WA, TLE, and RE defects by finding the smallest failing test case via `scripts/stress.py` instead of spoiling the bug or patching the solution directly.

## Guardrails

1. **Counterexample Only:** Do NOT explain the root-cause bug or rewrite the user's solution on the first pass. Return only the minimal counterexample (`input.txt`, `expected.txt`, `actual.txt`) and a 1-line verdict summary (`WA`, `RTE`, or `TLE`).
2. **Small Bounds First:** Start generator bounds small (`N <= 6..10`, small values) so the counterexample is immediately traceable by hand.
3. **Respect Contest Integrity:** Refuse stress-test generation during live rated contests or measurement virtual contests (see [AGENTS.md](../../../AGENTS.md)).
4. **Post-Counterexample Coaching:** Let the user diagnose the failing case first. Only provide `L1 -> L3` hints (`<= 5` lines of code) if the user asks.

## Workflow

1. **Create Generator:** Adapt [templates/stress_gen.py](../../../templates/stress_gen.py) (accepts `seed` in `argv[1]`) to emit valid random small inputs for the problem.
2. **Create Brute Oracle:** Write a simple, obviously correct brute-force oracle (Python is fine even when testing a `.cpp` solution). Omit `--brute` and pass `--checker` if the problem allows multiple valid outputs.
3. **Run Stress Runner:** `scripts/stress.py` auto-detects `.py` and `.cpp`, compiles C++20 once, and stops on the first failure:
   ```bash
   uv run --frozen python scripts/stress.py \
     --sol <solution.py|solution.cpp> \
     --brute <brute.py|brute.cpp> \
     --gen <gen.py> \
     --cases 200 \
     --timeout 2.0 \
     --out-dir .local/stress
   ```
   - Add `--sanitize` for C++20 solutions to catch UB/OOB with ASan/UBSan.
   - Add `--checker <checker.py|checker.cpp>` for custom-judge problems (`<checker> <input> <expected> <actual>`, exit `0` = pass).
4. **Report Minimal Artifact:** Inspect `.local/stress/meta.json`, `.local/stress/input.txt`, `.local/stress/expected.txt`, and `.local/stress/actual.txt`. If the failing input is still large, tighten generator bounds and re-run to shrink it before presenting.
