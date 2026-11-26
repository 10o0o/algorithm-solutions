# 출근 기록
# https://acmicpc.net/problem/14238

import sys
from functools import cache

input = sys.stdin.readline


def solve() -> None:
    log = input().strip()
    a, b, c = 0, 0, 0
    for ch in log:
        if ch == "A":
            a += 1
        elif ch == "B":
            b += 1
        elif ch == "C":
            c += 1

    @cache
    def dfs(a, b, c, last, prev):
        if a == b == c == 0:
            return ""

        if a:
            ans = dfs(a - 1, b, c, "A", last)
            if ans is not None:
                return "A" + ans

        if b and last != "B":
            ans = dfs(a, b - 1, c, "B", last)
            if ans is not None:
                return "B" + ans

        if c and last != "C" and prev != "C":
            ans = dfs(a, b, c - 1, "C", last)
            if ans is not None:
                return "C" + ans

        return None

    ans = dfs(a, b, c, "", "")
    if ans is None:
        print(-1)
    else:
        print(ans)


if __name__ == "__main__":
    solve()
