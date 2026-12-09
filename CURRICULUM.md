# High-Rank CP Curriculum (`10o0o`)

Roadmap from **AtCoder Green (1090)** and **Codeforces Unrated** to **AtCoder Orange/Red (2400–2800+)** and **Codeforces Red (2400+)** using Python (PyPy3) as the primary language with an optional C++20 escalation track.

See [AGENTS.md](AGENTS.md) for sparring rules and [TRACKER.yaml](TRACKER.yaml) for live state.

---

## 1. Phase Milestones

| Phase | AtCoder Target | Codeforces Target | Core Focus |
| --- | --- | --- | --- |
| **Phase 1** | Green (1090) -> **Blue (1600)** | Unrated -> **Expert (1600)** | ABC A–E consistency, greedy/constructive invariants, standard DP, BFS/DFS/shortest paths, DSU/Fenwick/Segtree |
| **Phase 2** | Blue (1600) -> **Yellow (2000)** | Expert (1600) -> **Candidate Master (1900)** | ABC F / ARC A–C, tree DP, rerooting, bitmask/digit DP, binary search on answer, offline queries, Mo's / small-to-large |
| **Phase 3** | Yellow (2000) -> **Orange (2400)** | CM (1900) -> **Master (2100)** | ARC C–D / AGC A–B, lazy segtree, flows & bipartite matching, SCC/2-SAT, string algorithms (Z/KMP/SA), combinatorics & NTT |
| **Phase 4** | Orange (2400) -> **Red (2800+)** | Master (2100) -> **Grandmaster / Red (2400+)** | AGC B–D / CF Div.1 C–E, Li Chao / CHT, slope trick, alien trick, matroid/game theory, Library Checker verification |

---

## 2. Weekly Routine (10–15 Hours / Week)

| Session Type | Frequency | Details |
| --- | --- | --- |
| **ThemeCP / Virtual Contests** | 2–3x / week | 60–120 min timed sets with **zero AI help**; log postmortem with failure codes |
| **Blind +200 Archive Solving** | 2–3x / week | Pick unsolved problems at `current_rating + 200` with **tags hidden** |
| **Daily Re-solve Queue** | Daily (15–30m) | Clear due `D+3` and `D+14` items in [TRACKER.yaml](TRACKER.yaml) from scratch without hints |
| **Weekend Rated Contests** | 1–2x / week | Live AtCoder (ABC/ARC) and Codeforces rounds; upsolve first 1–2 missed problems within 48h |

---

## 3. Curated Resource Map

- **Timed Practice & Discovery:** [ThemeCP](https://themecp.vercel.app/), [Kenkoooo (AtCoder Problems)](https://kenkoooo.com/atcoder/)
- **Structured Syllabi:** [USACO Guide](https://usaco.guide/), [YouKn0wWho Academy](https://youkn0wwho.academy/topic-list), [Codeforces ITMO EDU](https://codeforces.com/edu/courses)
- **Reference & Math/DS:** [CP-Algorithms](https://cp-algorithms.com/)
- **Core Problem Sets:**
  - [AtCoder Educational DP Contest (EDPC)](https://atcoder.jp/contests/dp)
  - [Typical 90 (競プロ典型 90 問)](https://atcoder.jp/contests/typical90)
  - AtCoder Regular / Grand Contests (ARC / AGC)
  - [Library Checker (`judge.yosupo.jp`)](https://judge.yosupo.jp/) for template & data structure verification

---

## 4. Python / PyPy3 Strategy & C++20 Escalation

- **Default (Python / PyPy3):** Write clean, iterative Python in `lib/py/` and problem files. Avoid deep recursion (`sys.setrecursionlimit` overhead in PyPy3), use flat 1D arrays over nested lists/tuples, and use `sys.stdin.buffer.read` for fast I/O.
- **C++20 Escalation Trigger:** Escalate a problem or template to C++20 (`g++ -std=c++20 -O2 -Wall -Wextra`) only when:
  1. PyPy3 TLEs after constant-factor optimization (e.g., $N \ge 2\cdot 10^5$ with $O(N \log^2 N)$ or heavy inner loops),
  2. `std::bitset` word-level parallelism or `pb_ds` / AtCoder Library (ACL) is decisively faster, or
  3. Target rating reaches `2200+` where tight TLs appear regularly.

---

## 5. Failure Codes (Postmortem Taxonomy)

Every missed or overridden problem is tagged with one primary failure code:

- `OBS` — **Observation:** Missed key structural property, invariant, or parity/monotonicity.
- `MOD` — **Modeling:** Failed to reduce the problem to a graph, DP state, flow, or math formulation.
- `KNOW` — **Knowledge:** Unfamiliar with the required algorithm or data structure (**trigger focused topic study when `KNOW >= 2`**).
- `IMPL` — **Implementation:** Bugs, off-by-one errors, overflow/modulo, or edge cases despite having the right idea.
- `SPEED` — **Speed / Execution:** Too slow to derive/code in contest, or TLE due to complexity/constant factor.
