# 타일링 컬러링
# https://acmicpc.net/problem/35311

import sys

input = sys.stdin.readline


def solve():
    n, k = map(int, input().split())

    if 2 * k > n or n > 4 * k + 1:
        print("NO")
        return

    print("YES")

    for x in range(1, 2 * k):
        print(x, 0)

    extra = [(x, y) for x in range(1, 2 * k, 2) for y in (1, -1)]
    extra.append((2 * k, 0))

    for x, y in extra[: n - 2 * k]:
        print(x, y)


def main() -> None:
    t = int(input())
    while t:
        solve()
        t -= 1


if __name__ == "__main__":
    main()
