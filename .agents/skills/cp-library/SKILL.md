---
name: cp-library
description: Promote self-implemented, unit-tested, and Library Checker verified algorithms into lib/py/ (PyPy3-optimized) or lib/cpp/ (C++20 escalation).
---

# CP Library

Maintain a lean, verified competitive programming library in `lib/py/` (primary) and `lib/cpp/` (optional C++20 escalation) per [lib/README.md](../../../lib/README.md).

## Promotion Gates (All 3 Required)

1. **Self-Implemented:** Written from understanding without blind copy-paste.
2. **Unit-Tested:** Covered by edge-case and randomized brute-force tests in [tests/test_lib_py.py](../../../tests/test_lib_py.py) (or a dedicated test module under `tests/`).
3. **Judge-Verified:** Accepted on Library Checker (`yosupo/`, routed via `scripts/companion_router.py`) or an equivalent AtCoder/Codeforces problem.

## PyPy3 Standards (`lib/py/`)

- Reuse existing starters first: `lib/py/fast_io.py`, `lib/py/dsu.py`, `lib/py/segtree.py`, `lib/py/fenwick.py`.
- Keep modules **stdlib-only**, **iterative** (avoid deep recursion), and **monomorphic** (flat 1D `list[int]`, hoisted local variable bindings).
- Use `Generic[T]` rather than PEP 695 syntax so templates remain copy-paste compatible with AtCoder/Codeforces PyPy3 (Python 3.10).
- Guard integer-keyed `dict`/`set` against Codeforces anti-hash tests when fixed-size arrays cannot be used.

## C++20 Escalation (`lib/cpp/`)

- Escalate only when an optimal-complexity PyPy3 solution hits tight TL/constant-factor limits, needs `bitset`, or requires ACL (see [CURRICULUM.md](../../../CURRICULUM.md) and [lib/cpp/README.md](../../../lib/cpp/README.md)).
- Keep headers self-contained and compatible with [templates/cpp20.cpp](../../../templates/cpp20.cpp) under `g++ -std=c++20 -O2 -Wall -Wextra`.

## Verification

```bash
uv run --frozen python -m unittest tests/test_lib_py.py -v
g++ -std=c++20 -O2 -Wall -Wextra -fsyntax-only templates/cpp20.cpp
```
