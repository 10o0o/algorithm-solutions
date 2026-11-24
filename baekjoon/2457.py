# 공주님의 정원
# https://acmicpc.net/problem/2457

import sys

input = sys.stdin.readline


def solve() -> None:
    n = int(input())
    dates = []

    for _ in range(n):
        s_month, s_day, e_month, e_day = map(int, input().split())
        if s_month < 3:
            s_month = 3
            s_day = 1

        if e_month >= 12:
            e_month = 12
            e_day = 1

        dates.append((s_month * 100 + s_day, e_month * 100 + e_day))

    dates.sort(key=lambda date: (date[0], -date[1]))

    covered_end = 301
    i = 0
    ans = 0

    while i < n and covered_end < 1201:
        covered_end_cand = -1

        while i < n and dates[i][0] <= covered_end:
            covered_end_cand = max(covered_end_cand, dates[i][1])
            i += 1

        if covered_end_cand == -1:
            break

        covered_end = max(covered_end, covered_end_cand)
        ans += 1

    if covered_end < 1201:
        print(0)
    else:
        print(ans)


if __name__ == "__main__":
    solve()
