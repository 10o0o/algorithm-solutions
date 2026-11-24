# 히스토그램
# https://acmicpc.net/problem/1725

import sys

input = sys.stdin.readline


def solve() -> None:
    n = int(input())
    heights = [int(input()) for _ in range(n)]

    stk = []
    ans = 0
    heights.append(0)

    for i, height in enumerate(heights):
        while stk and heights[stk[-1]] > height:
            j = stk.pop()
            left = stk[-1] if stk else -1
            width = i - left - 1
            ans = max(ans, heights[j] * width)

        stk.append(i)

    print(ans)


if __name__ == "__main__":
    solve()
