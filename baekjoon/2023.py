# 신기한 소수
# https://acmicpc.net/problem/2023

import sys
from math import isqrt

input = sys.stdin.readline


def solve() -> None:
    n = int(input())
    ans = [2, 3, 5, 7]
    l = 1

    def is_prime(v):
        if v < 2:
            return False

        if v % 2 == 0:
            return False

        for div in range(3, isqrt(v) + 1, 2):
            if v % div == 0:
                return False

        return True

    while l != n:
        ans_t = []

        for num in ans:
            for d in (1, 3, 5, 7, 9):
                merged = num * 10 + d

                if is_prime(merged):
                    ans_t.append(merged)

        ans = ans_t
        l += 1

    print(*ans, sep="\n")


if __name__ == "__main__":
    solve()
