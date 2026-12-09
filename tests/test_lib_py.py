from __future__ import annotations

import io
import random
import unittest
from collections.abc import Callable

from lib.py.dsu import DSU
from lib.py.fast_io import FastScanner, FastWriter, read_ints, read_tokens
from lib.py.fenwick import FenwickTree
from lib.py.segtree import SegTree


class TestFastIO(unittest.TestCase):
    def test_scanner_parses_mixed_tokens_and_whitespace(self) -> None:
        raw = b"  42 -7\t3.5\nhello   world\r\n10 20 30\n"
        sc = FastScanner(raw)
        self.assertTrue(sc.has_next())
        self.assertEqual(sc.next_int(), 42)
        self.assertEqual(sc.next_int(), -7)
        self.assertAlmostEqual(sc.next_float(), 3.5)
        self.assertEqual(sc.next_str(), "hello")
        self.assertEqual(sc.next_bytes(), b"world")
        self.assertEqual(sc.next_ints(2), [10, 20])
        self.assertEqual(sc.rest_ints(), [30])
        self.assertFalse(sc.has_next())

    def test_scanner_empty_and_eof_raises(self) -> None:
        sc = FastScanner(b"   \n\t ")
        self.assertFalse(sc.has_next())
        with self.assertRaises(EOFError):
            sc.next_bytes()
        with self.assertRaises(EOFError):
            sc.next_ints(1)

    def test_scanner_from_binary_stream_and_helpers(self) -> None:
        raw = b"1 2 3\n4 5\n"
        self.assertEqual(read_tokens(raw), [b"1", b"2", b"3", b"4", b"5"])
        self.assertEqual(read_ints(raw), [1, 2, 3, 4, 5])
        sc = FastScanner(io.BytesIO(b"a b c"))
        self.assertEqual(sc.next_strs(3), ["a", "b", "c"])
        self.assertEqual(sc.next_ints(0), [])

    def test_fast_writer_flushes_once(self) -> None:
        buf = io.BytesIO()
        writer = FastWriter(buf)
        writer.writeln(123)
        writer.writeln("ok")
        writer.write_ints([4, 5, 6])
        self.assertEqual(buf.getvalue(), b"")
        writer.flush()
        self.assertEqual(buf.getvalue(), b"123\nok\n4 5 6\n")
        # Second flush is a no-op
        writer.flush()
        self.assertEqual(buf.getvalue(), b"123\nok\n4 5 6\n")


class TestDSU(unittest.TestCase):
    def test_edge_cases(self) -> None:
        empty = DSU(0)
        self.assertEqual(empty.components, 0)
        self.assertEqual(empty.groups(), [])

        single = DSU(1)
        self.assertEqual(single.find(0), 0)
        self.assertEqual(single.size(0), 1)
        self.assertTrue(single.same(0, 0))
        self.assertFalse(single.union(0, 0))
        self.assertEqual(single.groups(), [[0]])

        with self.assertRaises(ValueError):
            DSU(-1)
        with self.assertRaises(IndexError):
            single.find(-1)
        with self.assertRaises(IndexError):
            single.find(1)

    def test_randomized_against_naive_components(self) -> None:
        rng = random.Random(202601)
        for n in (1, 5, 25, 60):
            dsu = DSU(n)
            comp = list(range(n))
            for _ in range(n * 4):
                op = rng.randrange(4)
                a = rng.randrange(n)
                b = rng.randrange(n)
                if op == 0:
                    expected_merged = comp[a] != comp[b]
                    actual_merged = dsu.union(a, b)
                    self.assertEqual(actual_merged, expected_merged)
                    if expected_merged:
                        old, new = comp[b], comp[a]
                        comp = [new if c == old else c for c in comp]
                elif op == 1:
                    self.assertEqual(dsu.same(a, b), comp[a] == comp[b])
                elif op == 2:
                    expected_size = sum(1 for c in comp if c == comp[a])
                    self.assertEqual(dsu.size(a), expected_size)
                else:
                    leader = dsu.merge(a, b)
                    if comp[a] != comp[b]:
                        old, new = comp[b], comp[a]
                        comp = [new if c == old else c for c in comp]
                    self.assertEqual(dsu.find(a), leader)
                    self.assertEqual(dsu.find(b), leader)

            self.assertEqual(dsu.components, len(set(comp)))
            expected_groups: dict[int, list[int]] = {}
            for i, c in enumerate(comp):
                expected_groups.setdefault(c, []).append(i)
            actual_groups = sorted(sorted(g) for g in dsu.groups())
            self.assertEqual(actual_groups, sorted(expected_groups.values()))

    def test_deep_chain_iterative_path_halving(self) -> None:
        n = 5000
        dsu = DSU(n)
        for i in range(n - 1):
            self.assertTrue(dsu.union(i, i + 1))
        self.assertEqual(dsu.components, 1)
        self.assertEqual(dsu.size(0), n)
        self.assertTrue(dsu.same(0, n - 1))


class TestSegTree(unittest.TestCase):
    def test_edge_cases_and_bounds(self) -> None:
        empty = SegTree(lambda a, b: a + b, 0, 0)
        self.assertEqual(empty.all_prod(), 0)
        self.assertEqual(empty.prod(0, 0), 0)
        self.assertEqual(empty.max_right(0, lambda x: x <= 0), 0)
        self.assertEqual(empty.min_left(0, lambda x: x <= 0), 0)

        st = SegTree(lambda a, b: a + b, 0, [3, 1, 4])
        self.assertEqual(st.get(1), 1)
        self.assertEqual(st.prod(1, 1), 0)
        self.assertEqual(st.all_prod(), 8)

        with self.assertRaises(ValueError):
            SegTree(lambda a, b: a + b, 0, -1)
        with self.assertRaises(IndexError):
            st.get(-1)
        with self.assertRaises(IndexError):
            st.set(3, 10)
        with self.assertRaises(IndexError):
            st.prod(2, 1)
        with self.assertRaises(IndexError):
            st.prod(0, 4)
        with self.assertRaises(ValueError):
            st.max_right(0, lambda x: x < 0)
        with self.assertRaises(ValueError):
            st.min_left(3, lambda x: x < 0)

    def test_randomized_sum_and_max_right_min_left(self) -> None:
        rng = random.Random(202602)
        for n in (1, 2, 3, 7, 8, 15, 32):
            arr = [rng.randint(0, 10) for _ in range(n)]
            st = SegTree(lambda a, b: a + b, 0, arr)

            for _ in range(150):
                kind = rng.randrange(5)
                if kind == 0:
                    p = rng.randrange(n)
                    val = rng.randint(0, 10)
                    arr[p] = val
                    st.set(p, val)
                elif kind == 1:
                    p = rng.randrange(n)
                    self.assertEqual(st.get(p), arr[p])
                elif kind == 2:
                    left = rng.randint(0, n)
                    right = rng.randint(left, n)
                    self.assertEqual(st.prod(left, right), sum(arr[left:right]))
                    self.assertEqual(st.all_prod(), sum(arr))
                elif kind == 3:
                    left = rng.randint(0, n)
                    limit = rng.randint(0, 40)
                    pred: Callable[[int], bool] = lambda s, lim=limit: s <= lim
                    expected = left
                    acc = 0
                    while expected < n and pred(acc + arr[expected]):
                        acc += arr[expected]
                        expected += 1
                    self.assertEqual(st.max_right(left, pred), expected)
                else:
                    right = rng.randint(0, n)
                    limit = rng.randint(0, 40)
                    pred = lambda s, lim=limit: s <= lim
                    expected = right
                    acc = 0
                    while expected > 0 and pred(arr[expected - 1] + acc):
                        expected -= 1
                        acc += arr[expected]
                    self.assertEqual(st.min_left(right, pred), expected)

    def test_non_commutative_affine_monoid(self) -> None:
        mod = 998244353

        def op(
            f: tuple[int, int],
            g: tuple[int, int],
        ) -> tuple[int, int]:
            # Compose g(f(x)) where f(x) = a*x + b, g(x) = c*x + d
            a, b = f
            c, d = g
            return (c * a % mod, (c * b + d) % mod)

        identity = (1, 0)
        rng = random.Random(202603)
        n = 19
        arr = [(rng.randint(1, 20), rng.randint(0, 20)) for _ in range(n)]
        st = SegTree(op, identity, arr)

        for _ in range(100):
            if rng.randrange(2) == 0:
                p = rng.randrange(n)
                val = (rng.randint(1, 20), rng.randint(0, 20))
                arr[p] = val
                st.set(p, val)
            else:
                left = rng.randint(0, n)
                right = rng.randint(left, n)
                expected = identity
                for item in arr[left:right]:
                    expected = op(expected, item)
                self.assertEqual(st.prod(left, right), expected)


class TestFenwickTree(unittest.TestCase):
    def test_edge_cases_and_bounds(self) -> None:
        empty = FenwickTree(0)
        self.assertEqual(empty.prefix_sum(0), 0)
        self.assertEqual(empty.range_sum(0, 0), 0)
        self.assertEqual(empty.lower_bound(0), 0)
        self.assertEqual(empty.lower_bound(1), 0)

        ft = FenwickTree([0, 0, 5])
        self.assertEqual(ft.lower_bound(0), 0)
        self.assertEqual(ft.lower_bound(1), 2)
        self.assertEqual(ft.lower_bound(5), 2)
        self.assertEqual(ft.lower_bound(6), 3)

        with self.assertRaises(ValueError):
            FenwickTree(-1)
        with self.assertRaises(IndexError):
            ft.add(-1, 1)
        with self.assertRaises(IndexError):
            ft.add(3, 1)
        with self.assertRaises(IndexError):
            ft.prefix_sum(-1)
        with self.assertRaises(IndexError):
            ft.prefix_sum(4)
        with self.assertRaises(IndexError):
            ft.range_sum(2, 1)
        with self.assertRaises(IndexError):
            ft.range_sum(0, 4)

    def test_randomized_range_sum_and_lower_bound(self) -> None:
        rng = random.Random(202604)
        for n in (1, 2, 4, 7, 16, 33):
            arr = [rng.randint(0, 5) for _ in range(n)]
            ft = FenwickTree(arr)
            for _ in range(150):
                kind = rng.randrange(4)
                if kind == 0:
                    idx = rng.randrange(n)
                    delta = rng.randint(0, 5)
                    arr[idx] += delta
                    ft.add(idx, delta)
                elif kind == 1:
                    r = rng.randint(0, n)
                    self.assertEqual(ft.prefix_sum(r), sum(arr[:r]))
                elif kind == 2:
                    left = rng.randint(0, n)
                    right = rng.randint(left, n)
                    self.assertEqual(ft.range_sum(left, right), sum(arr[left:right]))
                else:
                    total = sum(arr)
                    target = rng.randint(-1, total + 3)
                    if target <= 0:
                        expected = 0
                    else:
                        acc = 0
                        expected = n
                        for i, v in enumerate(arr):
                            acc += v
                            if acc >= target:
                                expected = i
                                break
                    self.assertEqual(ft.lower_bound(target), expected)

    def test_negative_updates_for_range_sum(self) -> None:
        arr = [5, -3, 2, -1, 4]
        ft = FenwickTree(arr)
        ft.add(1, -4)
        arr[1] -= 4
        ft.add(3, 10)
        arr[3] += 10
        for left in range(len(arr) + 1):
            for right in range(left, len(arr) + 1):
                self.assertEqual(ft.range_sum(left, right), sum(arr[left:right]))


if __name__ == "__main__":
    unittest.main()
