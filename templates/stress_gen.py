#!/usr/bin/env python3
"""Starter random test generator for scripts/stress.py."""

from __future__ import annotations

import random
import sys


def generate(seed: int | None = None) -> str:
    rng = random.Random(seed)
    n = rng.randint(1, 10)
    arr = [rng.randint(-10, 10) for _ in range(n)]
    return f"{n}\n" + " ".join(map(str, arr)) + "\n"


def main() -> int:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else None
    sys.stdout.write(generate(seed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
