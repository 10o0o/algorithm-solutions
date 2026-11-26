# 너 봄에는 캡사이신이 맛있단다
# https://acmicpc.net/problem/15824

import sys

input = sys.stdin.readline


def solve() -> None:
    N = int(input())
    A = list(map(int, input().split()))
    A.sort()

    mod = 1_000_000_007
    ans = 0
    power = 1

    for i, x in enumerate(A):
        ans = (ans + (x - A[-1 - i]) * power) % mod
        power = power * 2 % mod

    print(ans)


if __name__ == "__main__":
    solve()
