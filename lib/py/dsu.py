"""Iterative Disjoint Set Union (path halving + union by size)."""

from __future__ import annotations


class DSU:
    """0-indexed Union-Find backed by a single flat int array (negative size at roots)."""

    __slots__ = ("components", "n", "parent")

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError(f"n must be non-negative, got {n}")
        self.n = n
        self.parent = [-1] * n
        self.components = n

    def find(self, x: int) -> int:
        if x < 0 or x >= self.n:
            raise IndexError(f"vertex out of range: {x}")
        parent = self.parent
        while parent[x] >= 0:
            px = parent[x]
            if parent[px] >= 0:
                parent[x] = parent[px]
            x = parent[x]
        return x

    def merge(self, a: int, b: int) -> int:
        """Merge components of a and b and return the new root leader."""
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return ra
        parent = self.parent
        if parent[ra] > parent[rb]:
            ra, rb = rb, ra
        parent[ra] += parent[rb]
        parent[rb] = ra
        self.components -= 1
        return ra

    def union(self, a: int, b: int) -> bool:
        """Merge components of a and b; return True if they were previously separate."""
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return False
        parent = self.parent
        if parent[ra] > parent[rb]:
            ra, rb = rb, ra
        parent[ra] += parent[rb]
        parent[rb] = ra
        self.components -= 1
        return True

    def same(self, a: int, b: int) -> bool:
        return self.find(a) == self.find(b)

    def size(self, x: int) -> int:
        return -self.parent[self.find(x)]

    def groups(self) -> list[list[int]]:
        buckets: dict[int, list[int]] = {}
        for i in range(self.n):
            root = self.find(i)
            bucket = buckets.get(root)
            if bucket is None:
                buckets[root] = [i]
            else:
                bucket.append(i)
        return list(buckets.values())
