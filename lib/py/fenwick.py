"""1-indexed Binary Indexed Tree (Fenwick Tree) with range_sum and lower_bound."""

from __future__ import annotations

from collections.abc import Sequence


class FenwickTree:
    """0-indexed API backed by a 1-indexed BIT array (_bit[1..n])."""

    __slots__ = ("_bit", "_highest_bit", "_n")

    def __init__(self, n_or_values: int | Sequence[int]) -> None:
        if isinstance(n_or_values, int):
            if n_or_values < 0:
                raise ValueError(f"size must be non-negative, got {n_or_values}")
            n = n_or_values
            bit = [0] * (n + 1)
        else:
            n = len(n_or_values)
            bit = [0] * (n + 1)
            for i, val in enumerate(n_or_values, start=1):
                bit[i] += val
                parent = i + (i & -i)
                if parent <= n:
                    bit[parent] += bit[i]

        self._n = n
        self._bit = bit
        self._highest_bit = 1 << (n.bit_length() - 1) if n > 0 else 0

    def add(self, index: int, delta: int) -> None:
        """Add delta to position index (0 <= index < n)."""
        if index < 0 or index >= self._n:
            raise IndexError(f"index out of range: {index}")
        bit = self._bit
        n = self._n
        i = index + 1
        while i <= n:
            bit[i] += delta
            i += i & -i

    def prefix_sum(self, right: int) -> int:
        """Return sum of elements in half-open [0, right) (0 <= right <= n)."""
        if right < 0 or right > self._n:
            raise IndexError(f"right out of range: {right}")
        bit = self._bit
        total = 0
        i = right
        while i > 0:
            total += bit[i]
            i -= i & -i
        return total

    def range_sum(self, left: int, right: int) -> int:
        """Return sum of elements in half-open [left, right) (0 <= left <= right <= n)."""
        if left < 0 or right < left or right > self._n:
            raise IndexError(f"invalid range [{left}, {right}) for n={self._n}")
        return self.prefix_sum(right) - self.prefix_sum(left)

    def lower_bound(self, target: int) -> int:
        """For non-negative weights, return smallest 0-based i with sum(0..i) >= target, or n.

        Returns 0 when target <= 0.
        """
        if target <= 0:
            return 0
        bit = self._bit
        n = self._n
        idx = 0
        step = self._highest_bit
        while step > 0:
            nxt = idx + step
            if nxt <= n and bit[nxt] < target:
                target -= bit[nxt]
                idx = nxt
            step >>= 1
        return idx
