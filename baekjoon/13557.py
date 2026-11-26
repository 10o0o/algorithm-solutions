# 수열과 쿼리 10
# https://acmicpc.net/problem/13557

import sys

input = sys.stdin.readline


def solve() -> None:
    N = int(input())
    A = list(map(int, input().split()))
    M = int(input())
    INF = float("inf")

    S = [0] * (N + 1)
    for i in range(N):
        S[i + 1] += S[i] + A[i]

    tl = len(S)
    tree = [(INF, -INF, -INF)] * (tl * 2)  # mn, mx, best

    for i in range(tl):
        tree[tl + i] = (S[i], S[i], -INF)

    def merge(a, b):
        return (min(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2], b[1] - a[0]))

    for i in range(tl - 1, 0, -1):
        tree[i] = merge(tree[i * 2], tree[i * 2 + 1])

    def query(l, r):
        l += tl
        r += tl

        left = right = (INF, -INF, -INF)

        while l <= r:
            if l & 1:
                left = merge(left, tree[l])
                l += 1
            if (r & 1) == 0:
                right = merge(tree[r], right)
                r -= 1

            l >>= 1
            r >>= 1

        return merge(left, right)

    ans = []

    for _ in range(M):
        al, ar, bl, br = map(int, input().split())

        if ar <= bl:
            ans.append(query(bl, br)[1] - query(al - 1, ar - 1)[0])
        else:
            left = query(al - 1, bl - 1)
            both = query(bl, ar - 1)
            right = query(ar, br)

            ans.append(
                max(
                    max(both[1], right[1]) - left[0],
                    right[1] - both[0],
                    both[2],
                )
            )

    print(*ans, sep="\n")


if __name__ == "__main__":
    solve()
