# 보석 게임
# https://acmicpc.net/problem/35416

import sys

input = sys.stdin.readline


def solve() -> None:
    n, m = map(int, input().split())
    a = [list(map(int, input().split())) for _ in range(n)]
    dp = [0] * m

    for i in range(n - 1, 0, -1):
        scores = [a[i][j] - dp[j] for j in range(m)]
        best_idx = max(range(m), key=lambda j: scores[j])
        best1 = scores[best_idx]
        best2 = max(
            (scores[j] for j in range(m) if j != best_idx), default=float("-inf")
        )

        new_dp = [0] * m

        for p in range(m):
            same = -dp[p]
            other = best2 if p == best_idx else best1

            new_dp[p] = max(same, other)

        dp = new_dp

    score = max(a[0][j] - dp[j] for j in range(m))

    if score <= 0:
        print(f"ibasic {-score}")
    else:
        print(f"djangg7 {score}")


if __name__ == "__main__":
    solve()
