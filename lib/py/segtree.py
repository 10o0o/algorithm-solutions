"""Iterative 2*size ACL-style monoid segment tree with max_right and min_left."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Generic, TypeVar

T = TypeVar("T")


class SegTree(Generic[T]):  # noqa: UP046 (keep PyPy3 3.10 compatibility)
    """0-indexed iterative segment tree over an arbitrary monoid (op, e)."""

    __slots__ = ("_d", "_e", "_n", "_op", "_size")

    def __init__(
        self,
        op: Callable[[T, T], T],
        e: T,
        v: int | Sequence[T],
    ) -> None:
        self._op = op
        self._e = e
        if isinstance(v, int):
            if v < 0:
                raise ValueError(f"size must be non-negative, got {v}")
            n = v
            init_values: Sequence[T] | None = None
        else:
            n = len(v)
            init_values = v

        size = 1 << (n - 1).bit_length() if n > 0 else 1
        d: list[T] = [e] * (2 * size)
        if init_values is not None and n > 0:
            d[size : size + n] = init_values
            for i in range(size - 1, 0, -1):
                d[i] = op(d[i << 1], d[i << 1 | 1])

        self._n = n
        self._size = size
        self._d = d

    def set(self, p: int, x: T) -> None:
        if p < 0 or p >= self._n:
            raise IndexError(f"index out of range: {p}")
        d = self._d
        op = self._op
        idx = p + self._size
        d[idx] = x
        idx >>= 1
        while idx:
            d[idx] = op(d[idx << 1], d[idx << 1 | 1])
            idx >>= 1

    def get(self, p: int) -> T:
        if p < 0 or p >= self._n:
            raise IndexError(f"index out of range: {p}")
        return self._d[p + self._size]

    def prod(self, left: int, right: int) -> T:
        """Return op(a[left], ..., a[right - 1]) on half-open [left, right)."""
        if left < 0 or right < left or right > self._n:
            raise IndexError(f"invalid range [{left}, {right}) for n={self._n}")
        d = self._d
        op = self._op
        sml = self._e
        smr = self._e
        l = left + self._size
        r = right + self._size
        while l < r:
            if l & 1:
                sml = op(sml, d[l])
                l += 1
            if r & 1:
                r -= 1
                smr = op(d[r], smr)
            l >>= 1
            r >>= 1
        return op(sml, smr)

    def all_prod(self) -> T:
        return self._d[1]

    def max_right(self, left: int, f: Callable[[T], bool]) -> int:
        """Return largest r in [left, n] such that f(prod(left, r)) is True."""
        if left < 0 or left > self._n:
            raise IndexError(f"left out of range: {left}")
        if not f(self._e):
            raise ValueError("predicate f(e) must be True")
        if left == self._n:
            return self._n

        d = self._d
        op = self._op
        size = self._size
        l = left + size
        sm = self._e
        while True:
            while (l & 1) == 0:
                l >>= 1
            if not f(op(sm, d[l])):
                while l < size:
                    l <<= 1
                    nxt = op(sm, d[l])
                    if f(nxt):
                        sm = nxt
                        l += 1
                return l - size
            sm = op(sm, d[l])
            l += 1
            if (l & -l) == l:
                break
        return self._n

    def min_left(self, right: int, f: Callable[[T], bool]) -> int:
        """Return smallest l in [0, right] such that f(prod(l, right)) is True."""
        if right < 0 or right > self._n:
            raise IndexError(f"right out of range: {right}")
        if not f(self._e):
            raise ValueError("predicate f(e) must be True")
        if right == 0:
            return 0

        d = self._d
        op = self._op
        size = self._size
        r = right + size
        sm = self._e
        while True:
            r -= 1
            while r > 1 and (r & 1):
                r >>= 1
            if not f(op(d[r], sm)):
                while r < size:
                    r = (r << 1) | 1
                    nxt = op(d[r], sm)
                    if f(nxt):
                        sm = nxt
                        r -= 1
                return r + 1 - size
            sm = op(d[r], sm)
            if (r & -r) == r:
                break
        return 0
