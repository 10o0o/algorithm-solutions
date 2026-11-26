# 철로
# https://acmicpc.net/problem/13334

import heapq
import sys

input = sys.stdin.readline


def solve() -> None:
    n = int(input())
    a = []
    for _ in range(n):
        h, o = map(int, input().split())
        h, o = min(h, o), max(h, o)
        a.append((h, o))
    d = int(input())

    a.sort(key=lambda x: x[1])
    ans = 0

    heap = []
    for h, o in a:
        heapq.heappush(heap, h)
        cri = o - d

        while heap and heap[0] < cri:
            heapq.heappop(heap)

        ans = max(ans, len(heap))

    print(ans)


if __name__ == "__main__":
    solve()
