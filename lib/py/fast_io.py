"""PyPy3-friendly fast I/O helpers using buffered byte reads and batched writes."""

from __future__ import annotations

import sys
from collections.abc import Iterable
from typing import Any, BinaryIO

RawInput = bytes | bytearray | memoryview | BinaryIO | None


def _load_bytes(data: RawInput = None) -> bytes:
    if data is None:
        return sys.stdin.buffer.read()
    if isinstance(data, (bytes, bytearray, memoryview)):
        return bytes(data)
    return data.read()


def read_tokens(data: RawInput = None) -> list[bytes]:
    """Read all whitespace-separated byte tokens from stdin or a byte source."""
    return _load_bytes(data).split()


def read_ints(data: RawInput = None) -> list[int]:
    """Read all whitespace-separated integers from stdin or a byte source."""
    return list(map(int, _load_bytes(data).split()))


class FastScanner:
    """Index-based byte-token scanner avoiding per-line Python I/O overhead."""

    __slots__ = ("_len", "_pos", "_tokens")

    def __init__(self, data: RawInput = None) -> None:
        self._tokens = _load_bytes(data).split()
        self._pos = 0
        self._len = len(self._tokens)

    def has_next(self) -> bool:
        return self._pos < self._len

    def next_bytes(self) -> bytes:
        pos = self._pos
        if pos >= self._len:
            raise EOFError("No more tokens in input")
        self._pos = pos + 1
        return self._tokens[pos]

    def next_str(self) -> str:
        return self.next_bytes().decode("ascii")

    def next_int(self) -> int:
        return int(self.next_bytes())

    def next_float(self) -> float:
        return float(self.next_bytes())

    def next_ints(self, n: int) -> list[int]:
        if n < 0:
            raise ValueError(f"n must be non-negative, got {n}")
        pos = self._pos
        end = pos + n
        if end > self._len:
            raise EOFError(f"Requested {n} ints, only {self._len - pos} tokens left")
        self._pos = end
        return list(map(int, self._tokens[pos:end]))

    def next_strs(self, n: int) -> list[str]:
        if n < 0:
            raise ValueError(f"n must be non-negative, got {n}")
        pos = self._pos
        end = pos + n
        if end > self._len:
            raise EOFError(f"Requested {n} strs, only {self._len - pos} tokens left")
        self._pos = end
        return [tok.decode("ascii") for tok in self._tokens[pos:end]]

    def rest_ints(self) -> list[int]:
        pos = self._pos
        self._pos = self._len
        return list(map(int, self._tokens[pos:]))


class FastWriter:
    """Buffered line writer that encodes and flushes output in a single write."""

    __slots__ = ("_buf", "_stream")

    def __init__(self, stream: BinaryIO | None = None) -> None:
        self._buf: list[str] = []
        self._stream = stream

    def writeln(self, value: Any = "") -> None:
        self._buf.append(str(value))

    def write_ints(self, values: Iterable[int]) -> None:
        self._buf.append(" ".join(map(str, values)))

    def flush(self) -> None:
        if not self._buf:
            return
        payload = ("\n".join(self._buf) + "\n").encode("ascii")
        target = self._stream if self._stream is not None else sys.stdout.buffer
        target.write(payload)
        self._buf.clear()
