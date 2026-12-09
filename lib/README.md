# CP Starter Library (`lib/`)

Lean, copy-paste-ready competitive programming library optimized for **Python (PyPy3)** with an optional **C++20** escalation slot ([lib/cpp/README.md](cpp/README.md)).

## Promotion Criteria

A template or data structure is promoted into `lib/` only when **all 3 gates** are satisfied:

1. **Self-implemented:** Written from understanding without blind copy-paste.
2. **Unit-tested:** Covered by deterministic edge-case and randomized brute-force tests (see [tests/test_lib_py.py](../tests/test_lib_py.py)).
3. **Judge-verified:** Accepted on [Library Checker (`judge.yosupo.jp`)](https://judge.yosupo.jp/) or an equivalent AtCoder/Codeforces problem.

## Starter Modules (`lib/py/`)

| Module | Contents | Complexity |
| --- | --- | --- |
| [py/fast_io.py](py/fast_io.py) | `FastScanner`, `FastWriter`, `read_ints`, `read_tokens` | $O(\text{input size})$ buffered I/O |
| [py/dsu.py](py/dsu.py) | `DSU` (iterative path halving + union by size, `groups`) | $O(\alpha(N))$ amortized |
| [py/segtree.py](py/segtree.py) | `SegTree` (iterative $2 \cdot \text{size}$ ACL-style monoid, `max_right`, `min_left`) | $O(\log N)$ update/query/search |
| [py/fenwick.py](py/fenwick.py) | `FenwickTree` (1-indexed BIT, $O(N)$ build, `range_sum`, `lower_bound`) | $O(\log N)$ update/query/search |

## PyPy3 Constant-Factor Optimization Cheat-Sheet

- **Buffered I/O:** Read the entire input once with `sys.stdin.buffer.read().split()` and flush output once with `"\n".join(out)`. Never call `print()` inside a $10^5$-iteration loop.
- **Avoid Deep Recursion:** PyPy3 has higher recursion overhead and JIT de-optimization on deep call stacks. Prefer iterative DFS/BFS, iterative path-halving DSU, and bottom-up segment trees.
- **Flat 1D `list[int]` Arrays:** Prefer flat 1D integer lists over lists of tuples, dataclasses, or nested lists. Pack 2D grids as `r * cols + c` and small pairs as `(a << 20) | b` when inner loops are hot.
- **Hoist Attribute Lookups:** Bind `d = self._d`, `op = self._op`, `parent = self.parent` to local variables before tight loops so PyPy3 avoids repeated attribute loads.
- **Keep Lists Monomorphic:** Do not mix `int` and `None`/`float` in the same hot list; PyPy3 specializes homogeneous `list[int]` storage.
- **Guard `dict`/`set` on Codeforces:** Prefer fixed-size arrays when keys are in `0..N`. When `dict`/`set` with integer keys is unavoidable, XOR keys with `random.getrandbits(64)` to prevent anti-hash hacks.
- **Know When to Escalate:** If an optimal-complexity PyPy3 solution still hits TL after constant-factor tuning, follow the escalation trigger in [CURRICULUM.md](../CURRICULUM.md) and switch to [lib/cpp/README.md](cpp/README.md).
