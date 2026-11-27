# 나무 심기
# https://acmicpc.net/problem/1280

import sys

input = sys.stdin.readline


def solve() -> None:
    MOD = 1_000_000_007
    N = int(input())
    A = [int(input()) for _ in range(N)]
    nodes = sorted(set(A))
    v_to_i = {v: i for i, v in enumerate(nodes)}
    EMPTY = (0, 0)  # sum, total_cnts
    tl = len(nodes)
    tree = [EMPTY] * (tl * 2)

    def update(idx):
        v = nodes[idx]
        tree_idx = idx + tl

        while tree_idx:
            coord_sum, count = tree[tree_idx]
            tree[tree_idx] = ((coord_sum + v) % MOD, count + 1)
            tree_idx //= 2

    def query(l, r):
        l += tl
        r += tl

        merged = (0, 0)

        while l <= r:
            if l & 1:
                merged = (merged[0] + tree[l][0], merged[1] + tree[l][1])
                l += 1
            if r & 1 == 0:
                merged = (merged[0] + tree[r][0], merged[1] + tree[r][1])
                r -= 1

            l //= 2
            r //= 2

        return merged

    ans = 1

    for i, v in enumerate(A):
        idx = v_to_i[v]
        update(idx)
        left = query(0, idx - 1)
        right = query(idx + 1, tl - 1)
        s = (v * left[1] - left[0]) + (right[0] - v * right[1])
        if i != 0:
            ans *= s
            ans %= MOD

    print(ans)


if __name__ == "__main__":
    solve()
