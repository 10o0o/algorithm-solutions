# 배달
# https://acmicpc.net/problem/1175

import sys
from collections import deque

input = sys.stdin.readline


def solve() -> None:
    n, m = map(int, input().split())
    grid = [input().strip() for _ in range(n)]
    dirs = ((-1, 0), (1, 0), (0, -1), (0, 1))
    full = 0b11

    sr = sc = -1
    gift_bit = {}
    for r, line in enumerate(grid):
        for c, cell in enumerate(line):
            if cell == "S":
                sr, sc = r, c
            elif cell == "C":
                gift_bit[r, c] = 1 << len(gift_bit)

    # visited[r][c][d][mask]
    visited = [[[[False] * 4 for _ in dirs] for _ in range(m)] for _ in range(n)]
    q = deque([(sr, sc, -1, 0, 0)])

    while q:
        r, c, d, mask, t = q.popleft()
        if mask == full:
            print(t)
            return

        for nd, (dr, dc) in enumerate(dirs):
            if nd == d:
                continue

            nr, nc = r + dr, c + dc

            if not (0 <= nr < n and 0 <= nc < m):
                continue

            if grid[nr][nc] == "#":
                continue

            next_mask = mask | gift_bit.get((nr, nc), 0)

            if visited[nr][nc][nd][next_mask]:
                continue

            visited[nr][nc][nd][next_mask] = True
            q.append((nr, nc, nd, next_mask, t + 1))

    print(-1)


if __name__ == "__main__":
    solve()
