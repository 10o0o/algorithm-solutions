# 연속합과 쿼리
# https://acmicpc.net/problem/16993

import sys

input = sys.stdin.readline


def solve() -> None:
    N = int(input())
    A = list(map(int, input().split()))
    M = int(input())
    INF = float("inf")
    EMPTY = (0, -INF, -INF, -INF)

    tree = [EMPTY] * (N * 2)  # total, pref, suff, best

    for i in range(N):
        tree[N + i] = (A[i], A[i], A[i], A[i])  # type: ignore

    def merge(a, b):
        m_best = max(a[3], b[3])
        m_best = max(m_best, a[2] + b[1])
        m_pref = max(a[1], a[0] + b[1])
        m_suff = max(b[2], a[2] + b[0])

        return (a[0] + b[0], m_pref, m_suff, m_best)

    for i in range(N - 1, 0, -1):
        tree[i] = merge(tree[2 * i], tree[2 * i + 1])

    def query(l, r):
        l += N - 1
        r += N - 1
        l_suff = l_best = r_pref = r_best = -INF

        while l <= r:
            if l & 1:
                total, pref, suff, best = tree[l]
                l_best = max(l_best, best, l_suff + pref)
                l_suff = max(suff, l_suff + total)
                l += 1

            if (r & 1) == 0:
                total, pref, suff, best = tree[r]
                r_best = max(r_best, best, suff + r_pref)
                r_pref = max(pref, total + r_pref)
                r -= 1

            l >>= 1
            r >>= 1

        return max(l_best, r_best, l_suff + r_pref)

    ans = [query(*map(int, input().split())) for _ in range(M)]
    print(*ans, sep="\n")


if __name__ == "__main__":
    solve()
