# 휴게소 세우기
# https://acmicpc.net/problem/1477

import sys

input = sys.stdin.readline


def solve() -> None:
    n, m, l = map(int, input().split())
    a = [0] + sorted(map(int, input().split())) + [l]

    lo, hi = 1, l

    def can(distance):
        cnt = 0

        for i in range(len(a) - 1):
            dist = a[i + 1] - a[i]

            if dist <= distance:
                continue

            rest = dist - distance
            rest += distance - 1
            cnt += rest // distance

        return cnt <= m

    while lo < hi:
        mid = (lo + hi) // 2

        if can(mid):
            hi = mid
        else:
            lo = mid + 1

    print(lo)


if __name__ == "__main__":
    solve()
