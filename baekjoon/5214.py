# 환승
# https://acmicpc.net/problem/5214

import sys
from collections import deque

input = sys.stdin.readline


def solve() -> None:
    n, k, m = map(int, input().split())
    graph = [[] for _ in range(n + m + 1)]

    for tube in range(n + 1, n + m + 1):
        for station in map(int, input().split()):
            graph[tube].append(station)
            graph[station].append(tube)

    q = deque([(1, 0)])
    scores = [-1] * (n + m + 1)
    scores[1] = 0

    while q:
        pos, score = q.popleft()

        for dest in graph[pos]:
            if scores[dest] != -1:
                continue

            scores[dest] = score + 1
            q.append((dest, score + 1))

    print(-1 if scores[n] == -1 else scores[n] // 2 + 1)


if __name__ == "__main__":
    solve()
