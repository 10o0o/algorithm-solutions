# C++20 Escalation Library (`lib/cpp/`)

Optional C++20 slot used only when PyPy3 hits tight time limits, heavy constant factors, `std::bitset`, or AtCoder Library (ACL) needs (see [CURRICULUM.md](../../CURRICULUM.md) and [templates/cpp20.cpp](../../templates/cpp20.cpp)).

## Compiler Flags

- **Standard / Release:**
  ```bash
  g++ -std=c++20 -O2 -Wall -Wextra solution.cpp -o solution.out
  ```
- **Sanitizer / Debug (`SAN=1`):**
  ```bash
  g++ -std=c++20 -O2 -g -Wall -Wextra -fsanitize=address,undefined solution.cpp -o solution.out
  ```
- **Syntax-only Check:**
  ```bash
  g++ -std=c++20 -O2 -Wall -Wextra -fsyntax-only templates/cpp20.cpp
  ```

## Optional Local AtCoder Library (ACL)

To use AtCoder Library headers (`#include <atcoder/dsu>`, `#include <atcoder/segtree>`, etc.) locally without committing third-party code:

1. Place a local clone at `third_party/ac-library` (ignored or kept local outside `lib/cpp/`).
2. Add `-Ithird_party/ac-library` to your `g++` command:
   ```bash
   g++ -std=c++20 -O2 -Wall -Wextra -Ithird_party/ac-library solution.cpp -o solution.out
   ```
3. Before submitting to judges without preinstalled ACL, expand headers into a single file using `third_party/ac-library/expander.py`.

## Promotion Criteria

Same 3 gates as [lib/README.md](../README.md):

1. **Self-implemented** (or minimal wrapper around verified standard/ACL primitives).
2. **Tested** against randomized brute-force stress tests (`scripts/stress.py --sanitize`).
3. **Judge-verified** on [Library Checker (`judge.yosupo.jp`)](https://judge.yosupo.jp/) or equivalent AtCoder/Codeforces problems.
